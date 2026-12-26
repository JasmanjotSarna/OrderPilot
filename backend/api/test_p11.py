from io import BytesIO
from types import SimpleNamespace

from openpyxl import load_workbook
from pypdf import PdfReader
from sqlalchemy.orm import Session

from api import main as m
from api.test_tenants import tenants  # noqa: F401
from api.ux import build_confirmation_pdf


def test_selection_and_pilot(tenants):  # noqa: F811
    c, h, b = tenants
    item = {"name": "Red wire", "sku": "RED", "brand": "Havells"}
    other = c.post("/products", headers=b, json=item).json()
    data = {"title": "Dealer rates", "selection_mode": "SELECTED_PRODUCTS"}
    assert c.post("/booklets", headers=h(), json=data).status_code == 422
    assert (
        c.post(
            "/booklets", headers=h(), json={**data, "product_ids": [other]}
        ).status_code
        == 404
    )
    assert (
        c.post(
            "/booklets", headers=h(), json={**data, "selection_mode": "SELECTED_BRANDS"}
        ).status_code
        == 422
    )
    c.post("/products", headers=h(), json=item)
    draft = c.post("/booklets", headers=h(), json={"title": "Everything"}).json()
    url = f"/booklets/{draft['id']}"
    for action in ("revise", "finalise", "pdf"):
        assert c.post(f"{url}/{action}", headers=b).status_code == 404
        assert c.post(f"{url}/{action}", headers=h("read")).status_code == 403
    assert c.get(f"{url}/summary", headers=b).status_code == 404
    res = c.post(
        "/pilot/ask", headers=h(), json={"query": "Havells ki price list bana do"}
    ).json()
    assert res["actions"][0]["brand"] == "Havells"
    assert (
        c.post(
            "/pilot/ask", headers=h(), json={"query": "Show products without prices"}
        ).json()["facts"]["missing_price"]
        == 1
    )


def test_catalogue_beyond_old_limits(tenants):  # noqa: F811
    c, h, _ = tenants
    bid = int(h()["X-Business-ID"])
    with Session(m.engine) as db:
        m.tenant(db, bid)
        db.add_all(
            m.Product(
                business_id=bid, sku=f"JP-{i}", name="Wire", price=2.5, aliases=[]
            )
            for i in range(5001)
        )
        db.commit()
    draft = c.post("/booklets", headers=h(), json={"title": "Full catalogue"}).json()
    assert draft["included_count"] == 5001 and not draft["truncated"]
    assert (
        c.post(f"/booklets/{draft['id']}/finalise", headers=h()).json()["product_count"]
        == 5001
    )
    pl = c.post(
        "/price-lists", headers=h(), json={"name": "Dealer", "discount_pct": 10}
    ).json()
    xlsx = c.get(f"/price-lists/{pl['id']}/excel", headers=h())
    rows = load_workbook(BytesIO(xlsx.content), read_only=True).active.values
    assert sum(1 for _ in rows) == 5002


def test_confirmation_full_text():
    order = SimpleNamespace(
        id=1,
        demo=True,
        status="Approved",
        created="2026-12-26",
        lines=[
            {
                "source": f"Wire {i}",
                "product": {"price": 1.005},
                "unit": "coil",
                "quantity": 1,
            }
            for i in range(51)
        ],
    )
    pdf = build_confirmation_pdf("Demo Electrical", order, None)
    body = " ".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "Wire 50" in body and "INR 51.51" in body and "NOT A TAX INVOICE" in body


def test_visual_cards_preserve_last_product_and_customer():
    from api.pdf_studio import render_booklet_pdf

    pdf = render_booklet_pdf(
        {
            "title": "Dealer",
            "template": "visual_catalogue",
            "customer_snapshot": {"name": "Sample Trader"},
        },
        [
            {"sku": f"TEST-{i}", "name": "Cable & switch", "price": 12.345}
            for i in range(11)
        ],
        {"legal_name": "Sample Electricals"},
    )
    pages = PdfReader(BytesIO(pdf)).pages
    assert "Sample Trader" in pages[0].extract_text()
    assert "TEST-10" in pages[-1].extract_text()
    assert "INR 12.35" in pages[-1].extract_text()
