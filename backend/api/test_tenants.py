import io
import os
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from api import main as m
from api import worker


@pytest.fixture
def tenants(monkeypatch, tmp_path):
    url = os.getenv("TEST_POSTGRES_URL")
    engine = (
        create_engine(url)
        if url
        else create_engine(
            "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
        )
    )
    monkeypatch.setattr(m, "engine", engine)
    monkeypatch.setattr(m, "auth", "supabase")
    monkeypatch.setattr(m, "store", m.adapters.LocalStore(tmp_path))
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "test")

    def user(url, headers, timeout):
        subject = headers["Authorization"].split()[1]
        return SimpleNamespace(
            raise_for_status=lambda: None, json=lambda: {"id": subject}
        )

    monkeypatch.setattr(m.httpx, "get", user)
    with TestClient(m.app) as c:
        with Session(engine) as db:
            businesses = [m.provision(db, uuid4().hex, True) for _ in range(2)]
            db.add_all(businesses)
            db.flush()
            first, second = [str(b.id) for b in businesses]
            for bid, name, role in [
                (first, "one", "owner"),
                (second, "two", "owner"),
                (first, "op", "operator"),
                (first, "read", "viewer"),
            ]:
                m.tenant(db, int(bid))
                db.add(m.Membership(business_id=int(bid), subject=name, role=role))
                db.flush()
            db.commit()

        def headers(name="one", bid=first):
            return {"Authorization": "Bearer " + name, "X-Business-ID": bid}

        yield c, headers, headers("two", second)
    engine.dispose()


def test_isolation(tenants):
    c, h, b = tenants
    a = h()
    assert c.get("/state").status_code == 401
    assert c.get("/state", headers=h("one", b["X-Business-ID"])).status_code == 403
    item = {"sku": "X", "name": "Private product", "aliases": ["taar"]}
    pid = c.post("/products", json=item, headers=a).json()
    oid = c.post(
        "/orders", json={"customer": "Private", "raw": "taar 2 pcs"}, headers=a
    ).json()
    assert c.get("/state", headers=b).json()["orders"] == []
    assert c.get("/audit", headers=b).json() == []
    assert c.post("/products", json={"sku": "X", "name": "other"}, headers=b).is_success
    assert c.post(f"/products?key={pid}", json=item, headers=b).status_code == 404
    assert c.delete(f"/products/{pid}", headers=b).status_code == 404
    other = c.post("/orders", json={"raw": "taar 2 pcs"}, headers=b).json()
    assert (
        c.get("/state", headers=b).json()["orders"][0]["lines"][0]["product_id"] is None
    )
    payload = {
        "status": "Approved",
        "revision": 0,
        "lines": [{"source": "taar", "product_id": pid, "quantity": 2, "unit": "pcs"}],
    }
    assert c.put(f"/orders/{other}", json=payload, headers=b).status_code == 404
    assert c.put(f"/orders/{oid}", json=payload, headers=b).status_code == 404
    assert c.put(f"/orders/{oid}", json=payload, headers=a).is_success
    assert c.post(f"/orders/{oid}/excel", headers=b).status_code == 404
    assert c.post(f"/orders/{oid}/excel", headers=a).is_success
    assert c.get("/state", headers=b).json()["orders"][0]["exports"] == []


def test_roles(tenants):
    c, h, _ = tenants
    assert c.post("/orders", headers=h("read"), json={"raw": "abc"}).status_code == 403
    assert c.get("/audit", headers=h("op")).status_code == 403
    assert (
        c.post(
            "/products", headers=h("op"), json={"sku": "a", "name": "abc"}
        ).status_code
        == 403
    )
    oid = c.post("/orders", headers=h("op"), json={"raw": "abc"}).json()
    payload = {
        "status": "Rejected",
        "revision": 0,
        "lines": [
            {"source": "abc", "product_id": None, "quantity": None, "unit": None}
        ],
    }
    assert c.put(f"/orders/{oid}", json=payload, headers=h("op")).status_code == 403
    assert c.get("/state", headers=h("read")).json()["orders"][0]["status"] == "Pending"


def test_private_images(tenants, monkeypatch):
    c, h, b = tenants
    oid = c.post("/orders", headers=h(), json={"raw": "abc"}).json()
    url = f"/orders/{oid}/files"
    headers = h() | {"content-type": "image/png"}
    assert c.post(url, headers=headers, content=b"not png").status_code == 422
    buf = io.BytesIO()
    Image.new("RGB", (2, 2)).save(buf, "PNG")
    data = buf.getvalue()
    assert (
        c.post(url, headers=b | {"content-type": "image/png"}, content=data).status_code
        == 404
    )
    key = c.post(url, headers=headers, content=data).json()
    path = f"/files/{key}"
    assert c.get(path, headers=b).status_code == 404
    assert c.delete(path, headers=b).status_code == 404
    assert c.get(path, headers=h()).content.startswith(b"\x89PNG")
    monkeypatch.setattr(m, "cutoff", lambda: "9999")
    assert c.get(path, headers=h()).status_code == 410
    assert c.delete(path, headers=h()).is_success
    assert c.get(path, headers=h()).status_code == 404
    assert not list(m.store.root.rglob(key))


def test_ai_consent_budget(tenants, monkeypatch):
    c, h, b = tenants
    monkeypatch.setattr(m, "provider", "gemini")
    monkeypatch.setenv("AI_DAILY_REQUESTS", "2")
    monkeypatch.setenv("AI_DAILY_MICRO_USD", "10")
    monkeypatch.setenv("AI_CALL_MICRO_USD", "6")
    monkeypatch.setattr(m.adapters, "suggest", lambda *args: (0, 55))
    c.post("/products", headers=h(), json={"sku": "a", "name": "abc"})
    assert c.post("/ai/suggest", headers=h(), json={"source": "abc"}).status_code == 422
    payload = {"source": "abc", "consent": True}
    headers = h() | {"Idempotency-Key": "test"}
    result = c.post("/ai/suggest", headers=headers, json=payload).json()
    assert result["status"] == "Queued"
    assert c.post("/ai/suggest", headers=headers, json=payload).json() == result
    url = "/jobs/" + result["id"]
    assert c.get(url, headers=b).status_code == 404
    worker.process(worker.claim())
    assert c.get(url, headers=h()).json()["status"] == "Review Required"
    assert (
        c.post(
            "/ai/suggest", headers=h() | {"Idempotency-Key": "other"}, json=payload
        ).status_code
        == 429
    )
    assert c.get("/ai/usage", headers=h()).json()[0]["tokens"] == 55
    assert c.get("/ai/usage", headers=b).json() == []


def test_provider_failure_consumes_quota(tenants, monkeypatch):
    c, h, _ = tenants
    c.post("/products", headers=h(), json={"sku": "x", "name": "wire"})
    monkeypatch.setattr(m, "provider", "ollama")
    monkeypatch.setenv("AI_DAILY_REQUESTS", "1")

    def bad_result(*args):
        raise ValueError("untrusted provider response")

    monkeypatch.setattr(m.adapters, "suggest", bad_result)
    payload = {"source": "wire", "consent": True}
    job = c.post(
        "/ai/suggest", json=payload, headers=h() | {"Idempotency-Key": "failed"}
    ).json()
    worker.process(worker.claim())
    assert c.get("/jobs/" + job["id"], headers=h()).json()["status"] == "Failed"
    assert (
        c.post(
            "/ai/suggest", json=payload, headers=h() | {"Idempotency-Key": "again"}
        ).status_code
        == 429
    )
    assert c.get("/ai/usage", headers=h()).json()[0]["outcome"] == "failed"


def test_remote_storage_contract(tenants, monkeypatch):
    c, h, b = tenants
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "placeholder")
    monkeypatch.setenv("STORAGE_BUCKET", "private")
    monkeypatch.setattr(m, "store", m.adapters.SupabaseStore("https://example.invalid"))
    calls = []

    def remote(method, url, **kwargs):
        calls.append((method, url, kwargs))
        return SimpleNamespace(raise_for_status=lambda: None, content=b"image")

    monkeypatch.setattr(m.httpx, "request", remote)
    oid = c.post("/orders", headers=h(), json={"raw": "abc"}).json()
    buf = io.BytesIO()
    Image.new("RGB", (2, 2)).save(buf, "JPEG")
    res = c.post(
        f"/orders/{oid}/files",
        headers=h() | {"content-type": "image/jpeg"},
        content=buf.getvalue(),
    )
    key = res.json()
    path = h()["X-Business-ID"] + "/" + key
    assert calls[0][1].endswith("/private/" + path)
    assert c.get("/files/" + key, headers=b).status_code == 404
    assert len(calls) == 1
    assert c.get("/files/" + key, headers=h()).content == b"image"
    assert c.delete("/files/" + key, headers=h()).is_success
    assert calls[-1][2]["json"] == {"prefixes": [path]}


def test_invalid_session_and_validation_redaction(tenants, monkeypatch):
    c, h, _ = tenants
    monkeypatch.setattr(
        m.httpx,
        "get",
        lambda *args, **kwargs: SimpleNamespace(
            raise_for_status=lambda: None,
            json=lambda: {"id": "one", "is_anonymous": True},
        ),
    )
    assert c.get("/state", headers=h()).status_code == 401
    password = "private-" * 100
    r = c.post("/session", json={"email": "x", "password": password})
    assert r.status_code == 422 and password not in r.text


def test_direct_upload_and_quotas(tenants, monkeypatch):
    c, h, b = tenants
    a = h() | {"Idempotency-Key": "order"}
    monkeypatch.setenv("ORDER_RPM", "1")
    payload = {"raw": "test 2 pcs"}
    oid = c.post("/orders", json=payload, headers=a).json()
    assert c.post("/orders", json=payload, headers=a).json() == oid
    assert c.post("/orders", json={"raw": "other"}, headers=a).status_code == 409
    assert c.post("/orders", json=payload, headers=h()).status_code == 429
    assert c.post("/orders", json=payload, headers=b).is_success
    monkeypatch.setattr(m, "storage", "supabase")
    monkeypatch.setattr(m.store, "sign", lambda path: path, raising=False)
    buf = io.BytesIO()
    Image.new("RGB", (2, 2)).save(buf, "PNG")
    spec = {"mime": "image/png", "size": len(buf.getvalue())}
    url = f"/orders/{oid}/upload"
    assert c.post(url, json=spec, headers=b).status_code == 404
    assert c.post(url, json=spec, headers=h("read")).status_code == 403
    assert (
        c.post(url, json=spec | {"size": m.adapters.LIMIT + 1}, headers=a).status_code
        == 422
    )
    result = c.post(url, json=spec, headers=a).json()
    m.store.apply("POST", result["url"], buf.getvalue())
    final = "/uploads/" + result["ticket"] + "/complete"
    assert c.post(final, headers=b).status_code == 404
    assert c.post(final, headers=a).json() == result["ticket"]
    assert c.post(final, headers=a).json() == result["ticket"]
    assert len(c.get(f"/orders/{oid}/files", headers=a).json()) == 1


def test_round_robin_retry_and_limits(tenants, monkeypatch):
    c, h, b = tenants
    monkeypatch.setattr(m, "provider", "ollama")
    monkeypatch.setenv("AI_DAILY_REQUESTS", "10")
    monkeypatch.setenv("AI_CONCURRENCY", "1")
    monkeypatch.setenv("AI_PROVIDER_RPM", "5000")
    monkeypatch.setenv("AI_PROVIDER_TPM", "50000000")
    for headers in [h(), b]:
        c.post("/products", headers=headers, json={"name": "wire", "sku": "w"})

    def queue(headers, key):
        return c.post(
            "/ai/suggest",
            headers=headers | {"Idempotency-Key": key},
            json={"source": "wire", "consent": True},
        ).json()["id"]

    first, second, other = queue(h(), "a"), queue(h(), "b"), queue(b, "c")
    monkeypatch.setenv("AI_PROVIDER_TPM", "1")
    assert worker.claim() is None
    monkeypatch.setenv("AI_PROVIDER_TPM", "50000000")
    ticket = worker.claim()
    assert ticket[0].id == first and worker.claim() is None

    def timeout(*args):
        raise m.httpx.ReadTimeout("test")

    monkeypatch.setattr(m.adapters, "suggest", timeout)
    worker.process(ticket)
    assert c.get("/jobs/" + first, headers=h()).json()["status"] == "Queued"
    monkeypatch.setattr(m.adapters, "suggest", lambda *args: (-1, 10))
    for expected in [other, second]:
        ticket = worker.claim()
        assert ticket[0].id == expected
        worker.process(ticket)
    with Session(m.engine) as db:
        db.get(m.Dispatch, first).due = 0
        db.commit()
    worker.process(worker.claim())
    result = c.get("/jobs/" + first, headers=h()).json()
    assert (
        result["status"] == "Completed"
        and result["attempts"] == 2
        and result["tokens"] == 10
    )


def test_db_policy(tenants):
    c, h, b = tenants
    pid = c.post(
        "/products", headers=h(), json={"sku": "private", "name": "secret"}
    ).json()
    assert c.get("/products?ids=" + str(pid), headers=b).json()["items"] == []
    if m.engine.dialect.name == "postgresql":
        with Session(m.engine) as db:
            # Intentionally omit application filters to test the database policy itself.
            assert not db.scalar(m.select(m.Product).where(m.Product.id == pid))
            m.tenant(db, int(b["X-Business-ID"]))
            assert not db.scalar(m.select(m.Product).where(m.Product.id == pid))
            db.add(
                m.Product(
                    business_id=int(h()["X-Business-ID"]),
                    sku="bad",
                    name="bad",
                    aliases=[],
                )
            )
            from sqlalchemy.exc import DBAPIError

            with pytest.raises(DBAPIError, match="row-level security"):
                db.flush()


def test_private_order_documents(tenants, monkeypatch):
    from openpyxl import Workbook
    from pypdf import PdfWriter

    c, h, b = tenants
    oid = c.post("/orders", headers=h(), json={"raw": "wire 2 pcs"}).json()
    monkeypatch.setattr(m, "storage", "supabase")
    monkeypatch.setattr(m.store, "sign", lambda path: path)

    def submit(mime, data):
        response = c.post(
            f"/orders/{oid}/upload", headers=h(), json={"mime": mime, "size": len(data)}
        )
        ticket = response.json()
        m.store.apply("POST", ticket["url"], data)
        return c.post("/uploads/" + ticket["ticket"] + "/complete", headers=h())

    pdf = PdfWriter()
    pdf.add_blank_page(width=120, height=120)
    buf = io.BytesIO()
    pdf.write(buf)
    doc = submit(m.adapters.PDF, buf.getvalue())
    assert doc.is_success
    assert c.get("/files/" + doc.json(), headers=b).status_code == 404
    assert submit(m.adapters.PDF, b"bad pdf").status_code == 422
    sheet = Workbook()
    sheet.active["A1"] = "Wire"
    buf = io.BytesIO()
    sheet.save(buf)
    assert submit(m.adapters.XLSX, buf.getvalue()).is_success
    sheet.active["B1"] = "=1+1"
    buf = io.BytesIO()
    sheet.save(buf)
    assert submit(m.adapters.XLSX, buf.getvalue()).status_code == 422
