from rapidfuzz.fuzz import token_sort_ratio

"""Durable tenant round-robin scheduler. Start with python -m api.worker."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
from fastapi import HTTPException
from sqlalchemy import delete, func, select, text
from sqlalchemy.orm import Session

from api import main as m


def allowance(db):
    total, cost = db.execute(
        m.scoped(db, m.Usage)
        .with_only_columns(
            func.count(m.Usage.id), func.coalesce(func.sum(m.Usage.reserved), 0)
        )
        .where(m.Usage.created >= m.now()[:10])
    ).one()
    price = int(os.getenv("AI_CALL_MICRO_USD", "0")) if m.provider == "gemini" else 0
    if m.provider == "gemini" and price <= 0:
        raise HTTPException(403, "Missing cost ceiling")
    if total >= int(os.getenv("AI_DAILY_REQUESTS", "0")) or cost + price > int(
        os.getenv("AI_DAILY_MICRO_USD", "0")
    ):
        raise HTTPException(429, "Daily AI budget reached")
    usage = m.Usage(provider=m.provider, business_id=db.info["bid"], reserved=price)
    db.add(usage)
    db.flush()
    return usage


def enqueue(db, source, key):
    if m.provider == "off" or not db.info["business"].ai_enabled:
        raise HTTPException(403, "AI disabled")
    receipt, old = m.reserve(db, "ai", key, source)
    if old:
        job = m.record(db, m.Job, receipt.target)
        return {"id": job.id, "status": job.status}
    products = [
        p
        for p in m.candidates(db, source)
        if not m.electrical.conflicts(source, p) and p.details.get("active", True)
    ]
    if not products:
        raise HTTPException(422, "No plausible catalogue candidates")
    choices = sorted(
        products,
        key=lambda p: token_sort_ratio(m.norm(source), m.norm(p.name)),
        reverse=True,
    )[:8]
    usage = allowance(db)
    jid = uuid4().hex
    receipt.target = jid
    db.add(
        m.Job(
            id=jid,
            business_id=db.info["bid"],
            key=key,
            provider=m.provider,
            source=source,
            choices=[{"name": p.name, "id": p.id} for p in choices],
            created=time.time(),
            status="Queued",
        )
    )
    db.add(m.Dispatch(id=jid, tenant=db.info["bid"], due=time.time()))
    usage.outcome = "queued:" + jid
    m.audit(db, "ai.request", jid)
    db.commit()
    return {"id": jid, "status": "Queued"}


def locked(db):
    if db.get_bind().dialect.name == "sqlite":
        db.execute(text("BEGIN IMMEDIATE"))
    else:
        db.execute(text("SELECT pg_advisory_xact_lock(70988231)"))


def claim():
    with Session(m.engine, expire_on_commit=False) as db:
        locked(db)
        ts = time.time()
        d = db.scalar(
            select(m.Dispatch)
            .join(m.Lane, m.Lane.id == m.Dispatch.tenant)
            .where(m.Dispatch.due <= ts)
            .order_by(m.Lane.served, m.Dispatch.due, m.Dispatch.id)
            .limit(1)
            .with_for_update()
        )
        if not d:
            return None
        m.tenant(db, d.tenant)
        business = db.scalar(
            select(m.Business).where(m.Business.id == d.tenant).with_for_update()
        )
        job = m.record(db, m.Job, d.id)
        if (
            not business.ai_enabled
            or m.provider != job.provider
            or job.attempts >= int(os.getenv("AI_ATTEMPTS", "3"))
        ):
            job.status = "Failed"
            job.finished = ts
            db.delete(d)
            db.commit()
            return None
        reserved = int(os.getenv("AI_TOKENS_PER_CALL", "8192"))
        if reserved <= 0 or reserved > int(os.getenv("AI_PROVIDER_TPM", "250000")):
            return None
        count, tokens = db.execute(
            select(func.count(), func.coalesce(func.sum(m.Capacity.tokens), 0)).where(
                m.Capacity.at > ts - 60
            )
        ).one()
        if count >= int(os.getenv("AI_PROVIDER_RPM", "30")) or tokens + reserved > int(
            os.getenv("AI_PROVIDER_TPM", "250000")
        ):
            return None
        if (
            db.scalar(
                select(func.count())
                .select_from(m.Dispatch)
                .where(m.Dispatch.lease.is_not(None), m.Dispatch.due > ts)
            )
            >= concurrency()
        ):
            return None
        if job.attempts:
            try:
                usage = allowance(db)
            except HTTPException:
                job.status = "Failed"
                job.finished = ts
                db.delete(d)
                db.commit()
                return None
        else:
            usage = db.scalar(
                m.scoped(db, m.Usage).where(m.Usage.outcome == "queued:" + job.id)
            )
        usage.outcome = "processing"
        db.execute(delete(m.Capacity).where(m.Capacity.at <= ts - 60))
        d.lease = uuid4().hex
        d.due = ts + 120
        db.add(m.Capacity(id=d.lease, at=ts, tokens=reserved))
        db.get(m.Lane, d.tenant).served = ts
        job.started = job.started or ts
        job.attempts += 1
        job.status = "Processing"
        db.commit()
        return job, d.lease, usage.id


def process(ticket):
    job, lease, usage_id = ticket
    start = time.monotonic()
    retry = False
    delay = 0.0
    index = None
    tokens = 0
    try:
        index, tokens = m.adapters.suggest(
            job.provider, job.source, [p["name"] for p in job.choices]
        )
    except httpx.HTTPStatusError as exc:
        retry = (
            exc.response.status_code in (408, 429) or exc.response.status_code >= 500
        )
        value = exc.response.headers.get("retry-after", "")
        delay = float(value) if value.isdigit() else 0
    except httpx.TransportError:
        retry = True
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        pass
    elapsed = time.monotonic() - start
    with Session(m.engine) as db:
        locked(db)
        m.tenant(db, job.business_id)
        dispatch = db.get(m.Dispatch, job.id)
        if not dispatch or dispatch.lease != lease:
            return
        saved = m.record(db, m.Job, job.id)
        usage = m.record(db, m.Usage, usage_id)
        usage.outcome = "completed" if index is not None else "failed"
        usage.tokens = tokens
        capacity = db.get(m.Capacity, lease)
        if capacity:
            capacity.tokens = max(capacity.tokens, tokens)
        saved.tokens += tokens
        saved.duration += elapsed
        if retry and saved.attempts < int(os.getenv("AI_ATTEMPTS", "3")):
            dispatch.due = time.time() + max(delay, 2**saved.attempts)
            dispatch.lease = None
            saved.status = "Queued"
        else:
            saved.finished = time.time()
            saved.status = "Failed" if index is None else "Completed"
            if index is not None and 0 <= index < len(job.choices):
                saved.status = "Review Required"
                saved.result = job.choices[index]["id"]
            db.delete(dispatch)
        db.commit()


def concurrency():
    return max(1, min(64, int(os.getenv("AI_CONCURRENCY", "4"))))


def run():
    m.init()
    with ThreadPoolExecutor(max_workers=concurrency()) as pool:
        pending = set()
        while True:
            for future in list(pending):
                if future.done():
                    if future.exception():
                        print("Worker error. Lease will expire.", flush=True)
                    pending.remove(future)
            ticket = claim() if len(pending) < concurrency() else None
            if ticket:
                pending.add(pool.submit(process, ticket))
            else:
                time.sleep(0.05 if pending else 0.25)


if __name__ == "__main__":
    run()
