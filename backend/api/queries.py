"""Bounded, tenant-scoped reads for the static client."""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import Query
from sqlalchemy import and_, func, or_, text

from api import main as m

Size = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
Sort = Literal["newest", "oldest"]
IST = timedelta(hours=5, minutes=30)


IssueFilter = Literal["", "unmatched", "missing_qty", "conflicts", "incomplete_pricing"]


def filtered(db, q, status, issue: str = ""):
    o, c = m.Order, m.Customer
    stmt = m.scoped(db, o).outerjoin(
        c, and_(o.customer_id == c.id, c.business_id == o.business_id)
    )
    if status:
        stmt = stmt.where(o.status == status)
    if issue:
        pg = db.get_bind().dialect.name == "postgresql"
        expand = (
            "json_array_elements(orders.lines) AS line(value)"
            if pg
            else "json_each(orders.lines) AS line"
        )
        if issue == "unmatched":
            cond = "(line.value->>'product_id') IS NULL" if pg else "json_extract(line.value,'$.product_id') IS NULL"
        elif issue == "missing_qty":
            cond = "(line.value->>'quantity') IS NULL" if pg else "json_extract(line.value,'$.quantity') IS NULL"
        elif issue == "conflicts":
            cond = "(line.value->>'status') = 'Conflicting Specification'" if pg else "json_extract(line.value,'$.status') = 'Conflicting Specification'"
        else:  # incomplete_pricing
            cond = (
                "(line.value->>'product_id') IS NOT NULL AND (line.value->'product'->>'price') IS NULL"
                if pg
                else "json_extract(line.value,'$.product_id') IS NOT NULL AND json_extract(line.value,'$.product.price') IS NULL"
            )
        stmt = stmt.where(o.status == "Pending", text(f"EXISTS (SELECT 1 FROM {expand} WHERE {cond})"))
    if q.strip():
        search = q.strip()
        match = search.upper().removeprefix("OP-")
        stmt = stmt.where(
            or_(
                c.name.icontains(search, autoescape=True),
                o.raw.icontains(search, autoescape=True),
                o.id == (int(match) if match.isdecimal() and len(match) < 10 else -1),
            )
        )
    return stmt


def page(db, q, status, offset, size, sort, issue: str = ""):
    o, e = m.Order, m.Export
    count = func.json_array_length(o.lines)
    exported = (
        m.scoped(db, e)
        .with_only_columns(func.count(e.id))
        .where(e.order_id == o.id)
        .correlate(o)
        .scalar_subquery()
    )
    stmt = filtered(db, q, status, issue).with_only_columns(
        o.id,
        o.created,
        o.status,
        m.Customer.name.label("customer"),
        count.label("items"),
        exported.label("exportCount"),
    )
    stmt = (
        stmt.order_by(o.created.desc(), o.id.desc())
        if sort == "newest"
        else stmt.order_by(o.created, o.id)
    )
    rows = db.execute(stmt.offset(offset).limit(size + 1)).mappings().all()
    return {"items": [dict(row) for row in rows[:size]], "more": len(rows) > size}


def history(
    db: m.DB,
    q: str = "",
    status: str = "",
    issue: IssueFilter = "",
    offset: Offset = 0,
    size: Size = 25,
    sort: Sort = "newest",
):
    result = page(db, q, status, offset, size, sort, issue)
    result["counts"] = dict(
        db.execute(
            filtered(db, q, status, issue)
            .with_only_columns(m.Order.status, func.count(m.Order.id))
            .group_by(m.Order.status)
        ).all()
    )
    return result


def detail(key: int, db: m.DB):
    order = m.record(db, m.Order, key)
    return {
        "id": key,
        "customer": m.record(db, m.Customer, order.customer_id).name
        if order.customer_id
        else None,
        "created": order.created,
        "status": order.status,
        "raw": order.raw,
        "lines": order.lines,
        "exports": list(
            db.scalars(
                m.scoped(db, m.Export)
                .with_only_columns(m.Export.created)
                .where(m.Export.order_id == key)
                .order_by(m.Export.id)
            )
        ),
    }


def dashboard(db: m.DB):
    o = m.Order
    counts = dict(
        db.execute(
            m.scoped(db, o)
            .with_only_columns(o.status, func.count(o.id))
            .group_by(o.status)
        ).all()
    )
    today = (datetime.now(UTC) + IST).date()
    start = (
        datetime.combine(today - timedelta(days=29), datetime.min.time(), tzinfo=UTC)
        - IST
    )
    pg = db.get_bind().dialect.name == "postgresql"
    day = (
        func.date(o.created, "+330 minutes")
        if not pg
        else func.to_char(
            text("orders.created::timestamptz AT TIME ZONE 'Asia/Kolkata'"),
            "YYYY-MM-DD",
        )
    )
    trend = dict(
        db.execute(
            m.scoped(db, o)
            .with_only_columns(day, func.count(o.id))
            .where(o.created >= start.isoformat())
            .group_by(day)
        ).all()
    )
    jobs = dict(
        db.execute(
            m.scoped(db, m.Job)
            .with_only_columns(m.Job.status, func.count(m.Job.id))
            .where(m.Job.status.in_(["Queued", "Processing", "Failed"]))
            .group_by(m.Job.status)
        ).all()
    )
    expand = (
        "json_array_elements(orders.lines) AS line(value)"
        if pg
        else "json_each(orders.lines) AS line"
    )
    pid = (
        "(line.value->>'product_id')::integer"
        if pg
        else "json_extract(line.value,'$.product_id')"
    )
    missing = (
        m.scoped(db, o)
        .with_only_columns(
            func.coalesce(
                func.sum(
                    text(
                        f"(SELECT count(*) FROM {expand} LEFT JOIN products p ON p.business_id=orders.business_id AND p.id={pid} WHERE p.id IS NULL)"
                    )
                ),
                0,
            )
        )
        .select_from(o)
        .where(o.status == "Pending")
    )
    return {
        "business": db.info["business"].name,
        "role": db.info["role"],
        "demo": m.demo,
        "direct": m.storage == "supabase",
        "provider": m.provider if db.info["business"].ai_enabled else "off",
        "total": sum(counts.values()),
        "today": trend.get(str(today), 0),
        "trend": trend,
        "counts": counts,
        "jobs": jobs,
        "unmatched": int(db.scalar(missing) or 0),
        "recent": page(db, "", "", 0, 5, "newest")["items"],
    }


def register(app):
    app.get("/dashboard")(dashboard)
    app.get("/orders")(history)
    app.get("/orders/{key}")(detail)
