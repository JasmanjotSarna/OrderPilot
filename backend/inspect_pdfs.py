"""Generate sample Phase 5D/5E PDFs and render them to PNGs for visual inspection."""

from pathlib import Path

import pypdfium2 as pdfium

from api import finance, pdf_studio

out_dir = Path("../evidence/pdfs")
out_dir.mkdir(parents=True, exist_ok=True)

sample_lines = [
    {"kind": "heading", "name": "Cables & Wires"},
    {"kind": "item", "name": "Havells 1.5 sqmm Red Wire 90m", "brand": "Havells", "unit": "coil", "quantity": 10, "unit_price": 1450, "discount_pct": 5, "discount_fixed": 0, "tax_rate": 18, "optional": False},
    {"kind": "item", "name": "Polycab 2.5 sqmm Black Wire 90m", "brand": "Polycab", "unit": "coil", "quantity": 5, "unit_price": 2350, "discount_pct": 0, "discount_fixed": 0, "tax_rate": 18, "optional": False},
    {"kind": "heading", "name": "Switchgear"},
    {"kind": "item", "name": "Schneider 32A DP MCB C Curve 10kA", "brand": "Schneider", "unit": "pcs", "quantity": 20, "unit_price": 420, "discount_pct": 0, "discount_fixed": 0, "tax_rate": 18, "optional": False},
]
calc = finance.calculate_quotation(sample_lines, freight=350)
q_data = {
    "number": "QT-2026-0001",
    "created": "2026-12-25T10:00:00Z",
    "valid_until": "2027-01-10",
    "subject": "Electrical Material Supply — Jaipur Site",
    "lines": calc["lines"],
    "totals": calc["totals"],
    "terms": "100% advance against proforma. Delivery within 2 working days in Jaipur NCR.",
    "business_snapshot": {"legal_name": "Sarna Electricals Pvt Ltd", "gstin": "08AAACS1234A1Z5", "phone": "+91 98110 00000", "email": "sales@sarnaelectricals.in", "branding": {"primary_color": "#2563EB"}},
    "customer_snapshot": {"name": "Gupta Traders & Contractors", "address": "MI Road, Jaipur, Rajasthan 302001"},
}

for tpl in ("executive", "modern", "compact_trade", "showcase"):
    pdf_b = pdf_studio.render_quotation_pdf(q_data, template=tpl)
    (out_dir / f"quotation_{tpl}.pdf").write_bytes(pdf_b)
    if tpl in ("executive", "modern"):
        doc = pdfium.PdfDocument(pdf_b)
        doc[0].render(scale=1.0).to_pil().save(out_dir / f"quotation_{tpl}_p1.png")
        doc.close()

prods = [
    {"sku": "HAV-15-RED", "name": "Havells 1.5 sqmm Red Wire 90m", "brand": "Havells", "unit": "coil", "price": 1450, "list_price": 1305},
    {"sku": "POL-25-BLK", "name": "Polycab 2.5 sqmm Black Wire 90m", "brand": "Polycab", "unit": "coil", "price": 2350, "list_price": 2115},
    {"sku": "ANC-6A-SW", "name": "Anchor Roma 6A 1-Way Switch", "brand": "Anchor", "unit": "pcs", "price": 45, "list_price": 40.5},
    {"sku": "SCH-32A-DP", "name": "Schneider 32A DP MCB 10kA", "brand": "Schneider", "unit": "pcs", "price": 420, "list_price": 378},
]
for tpl, show_p in [("editorial", True), ("wholesale", True), ("compact_price", False), ("visual_grid", True), ("promotional", True)]:
    b_pdf = pdf_studio.render_booklet_pdf(
        {"title": "2026 Electrical Wholesale Catalogue", "subtitle": "Authorized Dealer Price List", "template": tpl, "show_prices": show_p},
        prods,
        q_data["business_snapshot"],
    )
    (out_dir / f"booklet_{tpl}.pdf").write_bytes(b_pdf)
    if tpl in ("editorial", "visual_grid"):
        doc = pdfium.PdfDocument(b_pdf)
        for pi in range(min(2, len(doc))):
            doc[pi].render(scale=1.0).to_pil().save(out_dir / f"booklet_{tpl}_p{pi + 1}.png")
        doc.close()

print("PDF_SAMPLES_OK")
