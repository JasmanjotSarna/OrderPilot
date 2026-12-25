"""Phase 5 tests: Hinglish parsing, document/image/PDF/XLSX/CSV extraction, OCR, and zero-spend controls."""

import io

from openpyxl import Workbook
from PIL import Image, ImageDraw
from pypdf import PdfWriter

from api import ai_providers, electrical, extraction
from api.test_tenants import tenants  # noqa: F401


def test_advanced_hinglish_parsing():
    # Shared quantities
    lines = list(electrical.split("Polycab 2.5 red black blue 5-5 coil"))
    assert len(lines) == 3
    assert [row["quantity"] for row in lines] == [5.0, 5.0, 5.0]
    assert [row["unit"] for row in lines] == ["coil", "coil", "coil"]
    assert "red" in lines[0]["source"] and "black" in lines[1]["source"] and "blue" in lines[2]["source"]

    # Correction
    corr = list(electrical.split("32A DP MCB 10 pcs, sorry 10 nahi 15 karna"))
    assert len(corr) == 1 and corr[0]["quantity"] == 15.0

    # Cancellation
    canc = list(electrical.split("9W bulb 50 pcs, 12W bulb 25 pcs, 12W cancel kar dena"))
    assert len(canc) == 1 and "9W" in canc[0]["source"]

    # Devanagari Hindi + numerals
    hi = list(electrical.split("भाई 6 एम्पियर वाले स्विच 4 डब्बे भेज देना।"))
    assert len(hi) == 1 and hi[0]["quantity"] == 4.0 and hi[0]["unit"] == "dabbe"

    # "bhi same"
    same = list(electrical.split("Wire green 90m 10 rolls, blue bhi same"))
    assert len(same) == 2 and same[1]["quantity"] == 10.0 and same[1]["unit"] == "rolls"
    assert "blue" in same[1]["source"]

    # Note-only line ignored when products exist
    noted = list(electrical.split("Havells 1.5 red wire 10 coil\nRate purana lagana"))
    assert len(noted) == 1 and noted[0]["quantity"] == 10.0


def test_zero_spend_and_health(tenants, monkeypatch):  # noqa: F811
    c, h, _ = tenants
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_ZERO_SPEND", "1")
    health = c.get("/ai/health", headers=h()).json()
    assert health["zero_spend"] is True
    assert health["effective_provider"] == "off"
    try:
        ai_providers.extract_structured_with_ai("gemini", "Havells 1.5 red 2 coil")
        raise AssertionError("Should have blocked Gemini under zero-spend")
    except RuntimeError:
        pass


def test_document_extract_csv_xlsx_image(tenants):  # noqa: F811
    c, h, b = tenants
    p1 = c.post(
        "/products",
        headers=h(),
        json={"sku": "HAV-15-RED", "name": "Havells 1.5 sqmm Red Wire", "unit": "coil"},
    ).json()

    # 1. CSV extraction
    csv_bytes = b"SKU,Product,Qty,Unit\nHAV-15-RED,Havells 1.5 sqmm Red Wire,6,coil\n"
    res_csv = c.post(
        "/orders/extract?customer=Jaipur+Traders&filename=po.csv",
        headers=h() | {"Content-Type": "text/csv"},
        content=csv_bytes,
    )
    assert res_csv.status_code == 200
    body_csv = res_csv.json()
    assert body_csv["source_type"] == "csv" and body_csv["method"] == "deterministic_csv"
    order_csv = c.get(f"/orders/{body_csv['id']}", headers=h()).json()
    assert order_csv["lines"][0]["product_id"] == p1
    assert order_csv["lines"][0]["quantity"] == 6
    assert c.get(f"/orders/{body_csv['id']}", headers=b).status_code == 404

    # 2. XLSX extraction
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    ws.append(["Item Code", "Description", "Quantity", "UOM"])
    ws.append(["HAV-15-RED", "Havells 1.5 sqmm Red Wire", 4, "coil"])
    buf = io.BytesIO()
    wb.save(buf)
    res_xlsx = c.post(
        "/orders/extract?filename=po.xlsx",
        headers=h() | {"Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
        content=buf.getvalue(),
    )
    assert res_xlsx.status_code == 200
    assert res_xlsx.json()["method"] == "deterministic_xlsx"

    # 3. Synthetic PNG image OCR extraction
    img = Image.new("RGB", (600, 200), "white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 40), "Havells 1.5 sqmm Red Wire 5 coil", fill="black")
    ibuf = io.BytesIO()
    img.save(ibuf, format="PNG")
    res_img = c.post(
        "/orders/extract?filename=whatsapp.png",
        headers=h() | {"Content-Type": "image/png"},
        content=ibuf.getvalue(),
    )
    assert res_img.status_code == 200
    assert res_img.json()["source_type"] == "image"
    assert len(c.get(f"/orders/{res_img.json()['id']}/files", headers=h()).json()) == 1

    # 4. Low-res image quality warning
    small = Image.new("RGB", (200, 100), "white")
    small_buf = io.BytesIO()
    small.save(small_buf, format="PNG")
    _, warnings = extraction.preprocess_image(small_buf.getvalue())
    assert any("Low resolution" in w for w in warnings)

    # 5. Blank PDF classification
    pdf_buf = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(pdf_buf)
    assert extraction.classify_input("application/pdf", "scan.pdf", pdf_buf.getvalue()) == "scanned_pdf"
