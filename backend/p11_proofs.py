"""Generate synthetic print proofs and check every SKU, including repeats and order."""

import re
from io import BytesIO
from pathlib import Path

import pypdfium2
from pypdf import PdfReader

from api.pdf_studio import render_booklet_pdf

out = Path("../evidence/p11")
out.mkdir(parents=True, exist_ok=True)
for n in (1, 5, 20, 50, 100, 500, 501, 3000):
    products = [
        {
            "sku": f"JP-{i:05}",
            "name": f"Modular switch {i % 12 + 1} A / ivory white",
            "brand": "Demo Electric",
            "unit": "box",
            "price": 123456.785,
        }
        for i in range(n)
    ]
    pdf = render_booklet_pdf(
        {
            "title": "Dealer price list",
            "subtitle": "Synthetic sample",
            "template": "modern_corporate",
        },
        products,
        {"legal_name": "Jaipur Electricals / DEMO"},
    )
    (out / f"dealer-{n}.pdf").write_bytes(pdf)
    pages = [p.extract_text() for p in PdfReader(BytesIO(pdf)).pages]
    assert all("JP-" in p for p in pages)
    assert re.findall(r"JP-\d+", " ".join(pages)) == [p["sku"] for p in products]
    assert "1,23,456.79" in pages[0]
    doc = pypdfium2.PdfDocument(pdf)
    for i in {0, len(doc) - 1}:
        doc[i].render(scale=0.85).to_pil().save(out / f"dealer-{n}-p{i + 1}.png")
    doc.close()
    print(n, len(pages), flush=True)
