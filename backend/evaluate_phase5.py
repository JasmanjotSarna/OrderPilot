r"""Phase 5 multi-format document extraction evaluation (synthetic fixtures).

Run from backend/: ..\.venv\Scripts\python.exe evaluate_phase5.py
"""

import io
import time

from openpyxl import Workbook
from PIL import Image, ImageDraw
from pypdf import PdfWriter

from api import electrical, extraction


def _make_png(text_lines: list[str], size: tuple[int, int] = (700, 260)) -> bytes:
    img = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(img)
    y = 25
    for line in text_lines:
        draw.text((20, y), line, fill="black")
        y += 32
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_scanned_pdf(text_lines: list[str]) -> bytes:
    png_bytes = _make_png(text_lines)
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PDF")
    return buf.getvalue()


def _make_xlsx(rows: list[list[object]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    assert ws is not None
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def run_phase5_eval() -> None:
    fixtures: list[tuple[str, str, str, bytes, int]] = []

    # 1. Text orders (20)
    for i in range(20):
        txt = f"Havells 1.5 red wire {i + 1} coil, Anchor Roma 6A switch {i + 2} pcs"
        fixtures.append(("text", f"order_{i}.txt", "text/plain", txt.encode(), 2))

    # 2. CSV POs (10)
    for i in range(10):
        csv_b = (
            "SKU,Description,Qty,Unit\n"
            f"HAV-15-RED,Havells 1.5 sqmm Red Wire,{i + 1},coil\n"
            f"ANC-6A,Anchor Roma 6A Switch,{i + 3},pcs\n"
        ).encode()
        fixtures.append(("csv", f"po_{i}.csv", "text/csv", csv_b, 2))

    # 3. XLSX POs (10)
    for i in range(10):
        xlsx_b = _make_xlsx([
            ["Item Code", "Product Name", "Quantity", "UOM"],
            ["HAV-15-RED", "Havells 1.5 sqmm Red Wire", i + 2, "coil"],
            ["SCH-32A-DP", "Schneider 32A DP MCB", i + 1, "pcs"],
        ])
        fixtures.append((
            "xlsx",
            f"po_{i}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            xlsx_b,
            2,
        ))

    # 4. Synthetic WhatsApp / Printed PO PNGs (10)
    for i in range(10):
        png_b = _make_png([
            f"Havells 1.5 red wire {i + 2} coil",
            f"Schneider 32A DP MCB {i + 1} pcs",
        ])
        fixtures.append(("image", f"img_{i}.png", "image/png", png_b, 2))

    # 5. Scanned PDFs (5)
    for i in range(5):
        pdf_b = _make_scanned_pdf([
            f"Polycab 2.5 black wire {i + 3} coil",
            f"Philips 9W LED bulb {i + 5} pcs",
        ])
        fixtures.append(("scanned_pdf", f"scan_{i}.pdf", "application/pdf", pdf_b, 2))

    # 6. Blank / unreadable scanned PDF check (1)
    blank = io.BytesIO()
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.write(blank)
    assert extraction.classify_input("application/pdf", "blank.pdf", blank.getvalue()) == "scanned_pdf"

    summary: dict[str, dict[str, float]] = {}
    for kind, fname, mime, data, expected_count in fixtures:
        bucket = summary.setdefault(kind, {"docs": 0, "expected_lines": 0, "extracted_lines": 0, "ms": 0.0})
        t0 = time.perf_counter()
        res = extraction.extract_document(mime, data, filename=fname)
        if res.order.lines:
            got_count = len(res.order.lines)
        elif res.raw_text.strip():
            got_count = len(list(electrical.split(res.raw_text)))
        else:
            got_count = 0
        dt = (time.perf_counter() - t0) * 1000
        bucket["docs"] += 1
        bucket["expected_lines"] += expected_count
        bucket["extracted_lines"] += got_count
        bucket["ms"] += dt

    for kind, b in summary.items():
        recall = round(100 * b["extracted_lines"] / max(1, b["expected_lines"]), 1)
        avg_ms = round(b["ms"] / b["docs"], 1)
        print(f"{kind}: docs={int(b['docs'])} lines={int(b['extracted_lines'])}/{int(b['expected_lines'])} ({recall}%) avg_ms={avg_ms}")


if __name__ == "__main__":
    run_phase5_eval()
