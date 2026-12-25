"""Phase 7 UX API tests: analytics, catalogue health, customer profiles, duplicate check, repeat, revise, clarification, confirmation PDF."""

from io import BytesIO

from pypdf import PdfReader

from api.test_tenants import tenants  # noqa: F401


def test_ux_endpoints_and_isolation(tenants):  # noqa: F811
    c, h, b = tenants
    p1 = c.post(
        "/products",
        headers=h(),
        json={"sku": "HAV-15-RED", "name": "Havells 1.5 sqmm Red Wire", "brand": "Havells", "unit": "coil", "price": 1200.0},
    ).json()
    p2 = c.post("/products", headers=h(), json={"sku": "NO-PRICE", "name": "MCB 32A"}).json()
    assert p2 > 0

    # Catalogue health
    health = c.get("/catalogue/health", headers=h()).json()
    assert health["total_products"] == 2
    assert health["missing_prices"] == 1
    assert health["missing_units"] == 1
    assert c.get("/catalogue/health", headers=b).json()["total_products"] == 0

    # Create order with missing qty/product -> test clarification & duplicate check
    oid = c.post("/orders", headers=h(), json={"customer": "Gupta Electricals", "raw": "32A MCB 10"}).json()
    clar = c.post(f"/orders/{oid}/clarification", headers=h(), json={"language": "hinglish", "tone": "friendly"}).json()
    assert "Gupta Electricals" in clar["message"] and clar["issues"] >= 1
    assert c.post(f"/orders/{oid}/clarification", headers=b, json={}).status_code == 404

    dup = c.post("/orders/check-duplicate", headers=h(), json={"customer": "Gupta Electricals", "raw": "32A MCB 10"}).json()
    assert len(dup["duplicates"]) == 1 and dup["duplicates"][0]["id"] == oid
    assert c.post("/orders/check-duplicate", headers=b, json={"raw": "32A MCB 10"}).json()["duplicates"] == []

    # Approve order and test customer profile, repeat, revise, and confirmation PDF
    assert c.put(
        f"/orders/{oid}",
        headers=h(),
        json={"status": "Approved", "revision": 0, "lines": [{"source": "Havells 1.5 red wire", "product_id": p1, "quantity": 5, "unit": "coil"}]},
    ).status_code == 200

    cust_id = c.get("/customers", headers=h()).json()[0]["id"]
    assert c.get(f"/customers/{cust_id}", headers=b).status_code == 404
    assert c.put(f"/customers/{cust_id}", headers=h(), json={"phone": "9876543210", "contact_person": "Ramesh Gupta"}).status_code == 200
    prof = c.get(f"/customers/{cust_id}", headers=h()).json()
    assert prof["phone"] == "9876543210" and prof["approved_value"] == 6000.0

    # Repeat & Revise
    rep = c.post(f"/orders/{oid}/repeat", headers=h()).json()
    assert rep["id"] != oid
    rev = c.post(f"/orders/{oid}/revise", headers=h(), json={"raw": "HAV-15-RED 8 coil"}).json()
    assert rev["parent_order_id"] == oid

    # Confirmation PDF
    pdf_res = c.post(f"/orders/{oid}/confirmation-pdf", headers=h())
    assert pdf_res.status_code == 200 and pdf_res.headers["content-type"] == "application/pdf"
    reader = PdfReader(BytesIO(pdf_res.content))
    assert len(reader.pages) == 1
    assert c.post(f"/orders/{oid}/confirmation-pdf", headers=b).status_code == 404

    # Analytics summary
    analytics = c.get("/analytics/summary", headers=h()).json()
    assert analytics["verified_value"] == 6000.0
    assert c.get("/analytics/summary", headers=b).json()["verified_value"] == 0.0
