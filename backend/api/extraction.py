"""Phase 5 document classification, deterministic parsers, image preprocessing, and local OCR."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from openpyxl import load_workbook
from PIL import Image, ImageFilter, ImageOps
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from api.ai_providers import ExtractedLine, ExtractedOrder

_OCR_ENGINE: Any = None
MAX_PDF_RENDER_PAGES = 10


def _get_ocr() -> Any:
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR

        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


@dataclass
class ExtractionResult:
    source_type: str
    raw_text: str
    order: ExtractedOrder
    ocr_pages: list[dict[str, Any]] = field(default_factory=list)
    quality_warnings: list[str] = field(default_factory=list)
    method: str = "deterministic"


def classify_input(mime: str, filename: str = "", data: bytes = b"") -> str:
    lower = filename.lower()
    if mime == "text/csv" or lower.endswith(".csv"):
        return "csv"
    if (
        mime == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        or lower.endswith(".xlsx")
    ):
        return "xlsx"
    if mime == "application/pdf" or lower.endswith(".pdf"):
        if data:
            try:
                reader = PdfReader(io.BytesIO(data))
                text_chars = sum(
                    len((page.extract_text() or "").strip()) for page in reader.pages[:5]
                )
                return "digital_pdf" if text_chars >= 20 else "scanned_pdf"
            except (PyPdfError, ValueError, OSError, KeyError):
                return "scanned_pdf"
        return "digital_pdf"
    if mime in ("image/jpeg", "image/png") or lower.endswith((".jpg", ".jpeg", ".png")):
        return "image"
    return "text"


def preprocess_image(
    data: bytes, rotate_deg: int = 0
) -> tuple[Image.Image, list[str]]:
    """Correct EXIF orientation, optionally rotate, check resolution & blur, enhance contrast."""
    warnings: list[str] = []
    with Image.open(io.BytesIO(data)) as raw_img:
        img: Image.Image = ImageOps.exif_transpose(raw_img)
        if rotate_deg in (90, 180, 270):
            img = img.rotate(-rotate_deg, expand=True)
        rgb = img.convert("RGB")
    w, h = rgb.size
    if w < 400 or h < 300:
        warnings.append(f"Low resolution image ({w}x{h}px) — verify extracted items")
    gray = rgb.convert("L")
    edges = gray.filter(ImageFilter.FIND_EDGES)
    edge_var = float(np.var(np.asarray(edges, dtype=np.float32)))
    if edge_var < 120.0:
        warnings.append("Image may be blurry or low-contrast — verify quantities")
    enhanced = ImageOps.autocontrast(gray, cutoff=1).convert("RGB")
    return enhanced, warnings


def run_ocr_on_image(image: Image.Image) -> tuple[str, list[dict[str, Any]]]:
    """Run local CPU RapidOCR on a PIL Image. Returns combined text and line boxes."""
    try:
        ocr = _get_ocr()
    except ImportError:
        return "", []
    arr = np.asarray(image)
    result, _ = ocr(arr)
    if not result:
        return "", []
    lines_out: list[str] = []
    boxes: list[dict[str, Any]] = []
    for item in result:
        box, text, conf = item[0], str(item[1]).strip(), float(item[2])
        if not text:
            continue
        lines_out.append(text)
        xs = [int(pt[0]) for pt in box]
        ys = [int(pt[1]) for pt in box]
        boxes.append(
            {
                "text": text,
                "confidence": round(conf, 3),
                "bbox": [min(xs), min(ys), max(xs), max(ys)],
            }
        )
    return "\n".join(lines_out), boxes


def _header_map(headers: list[str]) -> dict[str, int]:
    mapping: dict[str, int] = {}
    aliases = {
        "sku": ("sku", "item code", "code", "part no", "part code"),
        "description": ("description", "product", "item", "stock item", "product name", "item name", "particulars"),
        "brand": ("brand", "make", "company"),
        "quantity": ("qty", "quantity", "nos", "order qty"),
        "unit": ("unit", "uom", "pack"),
        "rate": ("rate", "price", "mrp", "unit price"),
        "discount": ("discount", "disc", "disc %"),
    }
    for idx, h in enumerate(headers):
        clean = " ".join(str(h or "").strip().lower().split())
        for field_name, keys in aliases.items():
            if field_name not in mapping and any(clean == k or k in clean for k in keys):
                mapping[field_name] = idx
    return mapping


def _rows_to_order(rows: list[list[Any]], source_type: str) -> ExtractedOrder:
    order = ExtractedOrder(source_type=source_type)
    if not rows:
        return order
    header_idx = 0
    col_map: dict[str, int] = {}
    for idx, row in enumerate(rows[:10]):
        candidate = _header_map([str(c or "") for c in row])
        if "description" in candidate or "sku" in candidate:
            header_idx = idx
            col_map = candidate
            break
    if not col_map:
        order.warnings.append("Could not detect tabular header row; falling back to text lines")
        return order

    for row in rows[header_idx + 1 :]:
        if len(order.lines) >= 200:
            order.warnings.append("Truncated at 200 lines")
            break
        cells = [str(c).strip() if c is not None else "" for c in row]
        if not any(cells):
            continue
        desc = cells[col_map["description"]] if "description" in col_map and col_map["description"] < len(cells) else ""
        sku = cells[col_map["sku"]] if "sku" in col_map and col_map["sku"] < len(cells) else ""
        if not desc and not sku:
            continue
        qty: float | None = None
        if "quantity" in col_map and col_map["quantity"] < len(cells):
            raw_qty = cells[col_map["quantity"]].replace(",", "")
            try:
                val = float(raw_qty)
                if val > 0:
                    qty = val
            except ValueError:
                pass
        unit = cells[col_map["unit"]] if "unit" in col_map and col_map["unit"] < len(cells) else None
        brand = cells[col_map["brand"]] if "brand" in col_map and col_map["brand"] < len(cells) else None
        rate: float | None = None
        if "rate" in col_map and col_map["rate"] < len(cells):
            try:
                rval = float(cells[col_map["rate"]].replace(",", ""))
                if rval >= 0:
                    rate = rval
            except ValueError:
                pass
        orig = " | ".join(c for c in cells if c)
        order.lines.append(
            ExtractedLine(
                original_line=orig[:200],
                product_description=(desc or sku)[:200],
                sku=sku or None,
                brand=brand or None,
                quantity=qty,
                unit=unit or None,
                customer_rate=rate,
                provenance="customer_provided",
            )
        )
    return order


def extract_document(
    mime: str,
    data: bytes,
    filename: str = "",
    rotate_deg: int = 0,
) -> ExtractionResult:
    source_type = classify_input(mime, filename, data)
    if source_type == "csv":
        text = data.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        order = _rows_to_order(rows, "csv")
        raw = "\n".join(line.original_line for line in order.lines) or text[:12000]
        return ExtractionResult(source_type="csv", raw_text=raw, order=order, method="deterministic_csv")

    if source_type == "xlsx":
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True, keep_links=False)
        try:
            sheet = book.active
            xlsx_rows: list[list[Any]] = (
                [list(r) for r in sheet.iter_rows(values_only=True)] if sheet else []
            )
        finally:
            book.close()
        order = _rows_to_order(xlsx_rows, "xlsx")
        raw = "\n".join(line.original_line for line in order.lines)
        return ExtractionResult(source_type="xlsx", raw_text=raw, order=order, method="deterministic_xlsx")

    if source_type in ("digital_pdf", "scanned_pdf"):
        reader = PdfReader(io.BytesIO(data))
        pages_text: list[str] = []
        ocr_pages: list[dict[str, Any]] = []
        warnings: list[str] = []
        used_ocr = False
        pdf_doc = None
        for idx, page in enumerate(reader.pages[:MAX_PDF_RENDER_PAGES], start=1):
            txt = (page.extract_text() or "").strip()
            if len(txt) >= 20:
                pages_text.append(txt)
                ocr_pages.append({"page": idx, "method": "pdf_text", "text": txt, "boxes": []})
            else:
                if pdf_doc is None:
                    try:
                        import pypdfium2 as pdfium

                        pdf_doc = pdfium.PdfDocument(data)
                    except ImportError:
                        warnings.append(f"Page {idx} has no selectable text and PDF renderer is unavailable")
                        continue
                if idx - 1 < len(pdf_doc):
                    pil_img = pdf_doc[idx - 1].render(scale=2.0).to_pil()
                    if rotate_deg in (90, 180, 270):
                        pil_img = pil_img.rotate(-rotate_deg, expand=True)
                    ocr_txt, boxes = run_ocr_on_image(pil_img)
                    used_ocr = True
                    if not ocr_txt:
                        warnings.append(f"No text detected on page {idx}")
                    pages_text.append(ocr_txt)
                    ocr_pages.append({"page": idx, "method": "ocr", "text": ocr_txt, "boxes": boxes})
        if pdf_doc is not None:
            pdf_doc.close()
        if len(reader.pages) > MAX_PDF_RENDER_PAGES:
            warnings.append(f"PDF truncated to first {MAX_PDF_RENDER_PAGES} pages")
        combined = "\n".join(t for t in pages_text if t)
        return ExtractionResult(
            source_type=source_type,
            raw_text=combined,
            order=ExtractedOrder(source_type=source_type, warnings=warnings),
            ocr_pages=ocr_pages,
            quality_warnings=warnings,
            method="local_ocr" if used_ocr else "deterministic_pdf",
        )

    if source_type == "image":
        enhanced, warnings = preprocess_image(data, rotate_deg=rotate_deg)
        ocr_txt, boxes = run_ocr_on_image(enhanced)
        if not ocr_txt:
            warnings.append("No text detected in image — verify or enter lines manually")
        return ExtractionResult(
            source_type="image",
            raw_text=ocr_txt,
            order=ExtractedOrder(source_type="image", warnings=warnings),
            ocr_pages=[{"page": 1, "method": "ocr", "text": ocr_txt, "boxes": boxes}],
            quality_warnings=warnings,
            method="local_ocr",
        )

    text = data.decode("utf-8-sig", errors="replace")
    return ExtractionResult(
        source_type="text",
        raw_text=text,
        order=ExtractedOrder(source_type="text"),
        method="deterministic_text",
    )
