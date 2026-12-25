"""Phase 5C/5D/5E tests: Financial engine, Business Profile, Quotations, Revisions, Margin confidentiality, Booklets, and Security."""

from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader

from api import finance
from api.test_tenants import tenants  # noqa: F401


def test_financial_calculation_engine_and_words():
    res = finance.calculate_quotation(
        [
            {"kind": "heading", "name": "Wires"},
            {"kind": "item", "name": "Havells 1.5", "quantity": 1.5, "unit_price": 1000, "discount_pct": 10, "tax_rate": 18},
            {"kind": "item", "name": "Optional MCB", "quantity": 2, "unit_price": 500, "optional": True},
            {"kind": "item", "name": "Unpriced Item", "quantity": 3, "unit_price": None},
        ],
        freight=250,
    )
    t = res["totals"]
    assert t["subtotal"] == 1350.0
    assert t["line_discounts"] == 150.0
    assert t["charges"] == 250.0
    assert t["tax_total"] == 243.0
    assert t["grand_total"] == 1843.0
    assert t["missing_price_count"] == 1
    assert t["complete"] is False

    # Tax-inclusive check
    inc = finance.calculate_quotation(
        [{"kind": "item", "name": "Switch", "quantity": 2, "unit_price": 118, "tax_rate": 18}],
        tax_inclusive=True,
    )
    assert inc["totals"]["subtotal"] == 200.0
    assert inc["totals"]["tax_total"] == 36.0
    assert inc["totals"]["grand_total"] == 236.0

    # Indian words
    assert "Lakh" in finance.indian_amount_in_words(Decimal("124500.50"))
    with pytest.raises(ValueError):
        finance.calculate_quotation([{"kind": "item", "name": "Bad", "quantity": -1, "unit_price": 10}])


def test_sales_workspace_end_to_end_and_security(tenants):  # noqa: F811
    c, h, b = tenants

    # 1. Business Profile & Banking Masking
    prof_body = {
        "legal_name": "Sarna Electricals Pvt Ltd",
        "gstin": "08AAACS1234A1Z5",
        "phone": "9811000000",
        "banking": {"account_number": "123456789012", "ifsc": "HDFC0001234"},
        "branding": {"primary_color": "#2563EB"},
    }
    assert c.put("/business-profile", headers=h("op"), json=prof_body).status_code == 403
    assert c.put("/business-profile", headers=h(), json=prof_body).status_code == 200
    assert c.get("/business-profile", headers=h()).json()["banking"]["account_number"] == "123456789012"
    assert c.get("/business-profile", headers=h("op")).json()["banking"]["account_number"] == "****9012"

    # 2. Seed products (including secret purchase cost in details? Wait: Item schema puts details or import puts purchase)
    p1 = c.post(
        "/products",
        headers=h(),
        json={"sku": "HAV-15-RED", "name": "Havells 1.5 sqmm Red Wire", "brand": "Havells", "unit": "coil", "price": 1500.0},
    ).json()
    p2 = c.post(
        "/products",
        headers=h(),
        json={"sku": "ANC-6A-SW", "name": "Anchor Roma 6A Switch", "brand": "Anchor", "unit": "pcs", "price": 45.0},
    ).json()

    # 3. Hinglish Enquiry -> Quotation Draft
    q_enq = c.post(
        "/quotations/from-enquiry",
        headers=h(),
        json={"customer_name": "Gupta Traders", "raw": "Bhai Havells 1.5 sqmm red wire 10 coil, Anchor Roma 6A switch 20 pcs"},
    ).json()
    assert q_enq["number"].startswith("QT-")
    assert q_enq["totals"]["grand_total"] == 15900.0

    # 4. Margin Confidentiality: owner allowed, operator/viewer/other tenant blocked
    assert c.get(f"/quotations/{q_enq['id']}/margin", headers=h("op")).status_code == 403
    assert c.get(f"/quotations/{q_enq['id']}/margin", headers=h("read")).status_code == 403
    assert c.get(f"/quotations/{q_enq['id']}/margin", headers=b).status_code == 404
    margin = c.get(f"/quotations/{q_enq['id']}/margin", headers=h()).json()
    assert "cost_coverage" in margin

    # 5. Revisions & Immutable Snapshots + Partial Update Preservation
    q_full = c.post(
        "/quotations",
        headers=h(),
        json={
            "customer_name": "Gupta Traders",
            "subject": "Full Quote",
            "tax_inclusive": False,
            "doc_discount_pct": 10,
            "freight": 500,
            "notes": "Keep this note",
            "terms": "Keep these terms",
            "lines": [{"kind": "item", "product_id": p1, "name": "Havells 1.5 sqmm Red Wire", "quantity": 2, "unit": "coil", "unit_price": 1500, "tax_rate": 18}],
        },
    ).json()
    # Partial draft save omitting freight/discount/notes/terms must preserve them
    q_saved = c.put(
        f"/quotations/{q_full['id']}",
        headers=h(),
        json={
            "version": q_full["version"],
            "lines": [{"kind": "item", "product_id": p1, "name": "Havells 1.5 sqmm Red Wire", "quantity": 3, "unit": "coil", "unit_price": 1500, "tax_rate": 18}],
        },
    ).json()
    assert q_saved["charges"]["freight"] == 500
    assert q_saved["charges"]["doc_discount_pct"] == 10
    assert q_saved["notes"] == "Keep this note"
    assert q_saved["terms"] == "Keep these terms"

    rev = c.post(f"/quotations/{q_enq['id']}/revise", headers=h()).json()
    assert rev["number"].endswith("-R1") and rev["parent_quotation_id"] == q_enq["id"]

    # Update profile after quotation creation: original snapshot remains unchanged
    c.put("/business-profile", headers=h(), json=prof_body | {"legal_name": "New Legal Name Ltd"})
    assert c.get(f"/quotations/{q_enq['id']}", headers=h()).json()["business_snapshot"]["legal_name"] == "Sarna Electricals Pvt Ltd"

    # 6. All 4 Quotation PDF templates
    for tpl in ("executive", "modern", "compact_trade", "showcase"):
        pdf_r = c.post(f"/quotations/{q_enq['id']}/pdf?template={tpl}", headers=h())
        assert pdf_r.status_code == 200
        reader = PdfReader(BytesIO(pdf_r.content))
        assert len(reader.pages) >= 1
    assert c.post(f"/quotations/{q_enq['id']}/pdf", headers=b).status_code == 404

    # 7. Enforced transitions: Draft -> Accepted must fail (409); Draft -> Finalized -> Accepted -> Converted
    assert c.post(f"/quotations/{q_enq['id']}/status?status=Accepted", headers=h()).status_code == 409
    assert c.post(f"/quotations/{q_enq['id']}/status?status=Finalized", headers=h()).status_code == 200
    assert c.post(f"/quotations/{q_enq['id']}/status?status=Accepted", headers=h()).status_code == 200
    conv = c.post(f"/quotations/{q_enq['id']}/convert", headers=h()).json()
    assert conv["status"] == "Converted to Order" and conv["order_id"] >= 1
    converted_order = c.get(f"/orders/{conv['order_id']}", headers=h()).json()
    assert converted_order["lines"][0]["unit_price"] == 1500.0
    assert converted_order["lines"][0]["quotation_number"] == q_enq["number"]
    assert c.post(f"/quotations/{q_enq['id']}/convert", headers=h()).status_code == 409

    # 8. Price Lists & Booklet Studio (5 templates + price-free)
    pl = c.post("/price-lists", headers=h(), json={"name": "Dealer 10%", "kind": "dealer", "discount_pct": 10}).json()
    xl = c.get(f"/price-lists/{pl['id']}/excel", headers=h())
    assert xl.status_code == 200
    ws = load_workbook(BytesIO(xl.content)).active
    assert ws is not None and ws["F2"].value == 1350.0

    for tpl, show_p in [("editorial", True), ("wholesale", True), ("compact_price", False), ("visual_grid", True), ("promotional", True)]:
        bk = c.post(
            "/booklets",
            headers=h(),
            json={"title": f"Booklet {tpl}", "template": tpl, "show_prices": show_p, "product_ids": [p1, p2], "price_list_id": pl["id"]},
        ).json()
        bpdf = c.post(f"/booklets/{bk['id']}/pdf", headers=h())
        assert bpdf.status_code == 200
        assert len(PdfReader(BytesIO(bpdf.content)).pages) >= 1
        assert c.post(f"/booklets/{bk['id']}/pdf", headers=b).status_code == 404

    # 9. Balanced 50-product pagination & internal workspace name sanitization
    from api.pdf_studio import _paginate_balanced, _safe_biz_name, render_booklet_pdf

    assert [len(chunk) for chunk in _paginate_balanced(list(range(50)), 20)] == [17, 17, 16]
    assert _safe_biz_name({"name": "Local workspace"}) == "OrderPilot Sample Business"
    assert _safe_biz_name({"legal_name": "Sarna Electricals Pvt Ltd"}) == "Sarna Electricals Pvt Ltd"
    prods_50 = [{"sku": f"SKU-{i:03}", "name": f"Product {i}", "brand": "Havells", "unit": "pcs", "price": 100 + i} for i in range(50)]
    pdf_50 = render_booklet_pdf({"title": "50 Item Catalogue", "template": "wholesale", "show_prices": True}, prods_50, {"name": "Local workspace"})
    reader_50 = PdfReader(BytesIO(pdf_50))
    assert len(reader_50.pages) == 4  # 1 cover + 3 balanced pages (17, 17, 16)
    # Searchable vector text verification
    assert "OrderPilot Sample Business" in reader_50.pages[0].extract_text()
    assert "SKU-000" in reader_50.pages[1].extract_text()

    # 10. P10: ALL_PRODUCTS count accuracy, >500 no silent truncation, and FINALISED immutable snapshot
    bk_all = c.post(
        "/booklets",
        headers=h(),
        json={"title": "All Catalogue", "template": "modern_corporate", "show_prices": True, "selection_mode": "ALL_PRODUCTS", "product_ids": []},
    ).json()
    assert bk_all["product_count"] >= 2
    listed = c.get("/booklets", headers=h()).json()
    match_bk = next(x for x in listed if x["id"] == bk_all["id"])
    assert match_bk["product_count"] >= 2

    # Finalise booklet, then mutate product price & business name; finalised PDF must preserve original snapshot
    assert c.post(f"/booklets/{bk_all['id']}/finalise", headers=h()).status_code == 200
    c.put("/business-profile", headers=h(), json=prof_body | {"legal_name": "Mutated Name Corp"})
    snap_pdf = c.post(f"/booklets/{bk_all['id']}/pdf", headers=h())
    assert snap_pdf.status_code == 200
    snap_text = PdfReader(BytesIO(snap_pdf.content)).pages[0].extract_text()
    assert "NEW LEGAL NAME LTD" in snap_text.upper()
    assert "MUTATED NAME CORP" not in snap_text.upper()

    # 501 products must not silently truncate at 500
    prods_501 = [{"sku": f"BIG-{i:04}", "name": f"Bulk Item {i}", "brand": "Polycab", "unit": "pcs", "price": 100} for i in range(501)]
    pdf_501 = render_booklet_pdf({"title": "501 Item Catalogue", "template": "compact_price", "show_prices": True}, prods_501, {"legal_name": "Sarna Electricals Pvt Ltd"})
    all_501_text = "\n".join(pg.extract_text() for pg in PdfReader(BytesIO(pdf_501)).pages)
    assert "BIG-0500" in all_501_text
