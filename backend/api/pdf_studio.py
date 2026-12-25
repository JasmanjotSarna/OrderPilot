"""Professional multi-page A4 PDF generator for 4 Quotation templates and 5 Product Booklet templates."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

A4_W, A4_H = 1240, 1754  # A4 @ 150 DPI
MARGIN = 64

_FONT_CANDIDATES = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/Nirmala.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
_BOLD_CANDIDATES = [
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/NirmalaB.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    for path in (_BOLD_CANDIDATES if bold else _FONT_CANDIDATES):
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def _inr(val: Any) -> str:
    if val is None:
        return "—"
    num = float(val)
    return f"₹{num:,.2f}"


def _wrap(text: str, max_chars: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 <= max_chars:
            cur = (cur + " " + w).strip()
        else:
            if cur:
                lines.append(cur)
            cur = w[:max_chars]
    if cur:
        lines.append(cur)
    return lines or [""]


def _to_pdf_bytes(pages: list[Image.Image]) -> bytes:
    out = io.BytesIO()
    rgb_pages = [p.convert("RGB") for p in pages]
    rgb_pages[0].save(
        out,
        format="PDF",
        save_all=True,
        append_images=rgb_pages[1:],
        resolution=150.0,
    )
    return out.getvalue()


def _theme_for_quotation(template: str, brand_hex: str) -> dict[str, str]:
    if template == "modern":
        return {"accent": brand_hex or "#2563EB", "header_bg": "#F8FAFC", "header_fg": "#0F172A", "row_alt": "#F8FAFC"}
    if template == "compact_trade":
        return {"accent": "#0F172A", "header_bg": "#0F172A", "header_fg": "#FFFFFF", "row_alt": "#F1F5F9"}
    if template == "showcase":
        return {"accent": brand_hex or "#1D4ED8", "header_bg": "#1E293B", "header_fg": "#FFFFFF", "row_alt": "#F8FAFC"}
    # executive
    return {"accent": "#0F172A", "header_bg": "#0F172A", "header_fg": "#FFFFFF", "row_alt": "#F8FAFC"}


def render_quotation_pdf(
    quotation: dict[str, Any],
    template: str = "executive",
) -> bytes:
    """
    Render a multi-page A4 Quotation PDF.
    Strictly excludes purchase costs, margins, and internal notes.
    """
    biz = quotation.get("business_snapshot") or {}
    cust = quotation.get("customer_snapshot") or {}
    totals = quotation.get("totals") or {}
    lines = quotation.get("lines") or []
    brand_color = (biz.get("branding") or {}).get("primary_color") or "#2563EB"
    theme = _theme_for_quotation(template, brand_color)

    f_title = _font(32, bold=True)
    f_h2 = _font(22, bold=True)
    f_b = _font(17, bold=True)
    f_r = _font(17, bold=False)
    f_sm = _font(14, bold=False)

    compact = template == "compact_trade"
    row_h = 34 if compact else 44

    pages: list[Image.Image] = []

    def new_page(is_first: bool) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
        img = Image.new("RGB", (A4_W, A4_H), "#FFFFFF")
        d = ImageDraw.Draw(img)
        if is_first:
            d.rectangle([0, 0, A4_W, 138], fill=theme["header_bg"])
            d.rectangle([0, 138, A4_W, 143], fill=theme["accent"])
            biz_name = str(biz.get("legal_name") or biz.get("name") or "OrderPilot Business")[:48]
            d.text((MARGIN, 30), biz_name, fill=theme["header_fg"], font=f_title)
            sub_parts = [x for x in (biz.get("phone"), biz.get("email"), f"GSTIN: {biz['gstin']}" if biz.get("gstin") else None) if x]
            if sub_parts:
                d.text((MARGIN, 78), " · ".join(sub_parts)[:85], fill=theme["header_fg"], font=f_sm)
            d.text((A4_W - 350, 32), "QUOTATION", fill=theme["header_fg"], font=f_title)
            d.text((A4_W - 350, 78), f"No: {quotation.get('number', 'QT')}", fill=theme["header_fg"], font=f_b)
            d.text((A4_W - 350, 102), f"Date: {str(quotation.get('created', ''))[:10]}", fill=theme["header_fg"], font=f_sm)
            y = 166
            d.text((MARGIN, y), f"To: {cust.get('name') or 'Valued Customer'}", fill="#111827", font=f_h2)
            if quotation.get("valid_until"):
                d.text((A4_W - 350, y + 4), f"Valid Until: {quotation['valid_until'][:10]}", fill="#475569", font=f_sm)
            y += 32
            addr = (cust.get("address") or "").strip()
            if addr:
                d.text((MARGIN, y), addr[:90], fill="#475569", font=f_sm)
                y += 24
            if quotation.get("subject"):
                d.text((MARGIN, y), f"Subject: {quotation['subject'][:85]}", fill="#334155", font=f_b)
                y += 28
            return img, d, y + 10
        else:
            d.rectangle([0, 0, A4_W, 64], fill="#F8FAFC")
            d.line([0, 64, A4_W, 64], fill="#CBD5E1", width=2)
            d.text((MARGIN, 20), f"Quotation {quotation.get('number', '')} (Continued)", fill="#334155", font=f_b)
            return img, d, 84

    def draw_table_header(d: ImageDraw.ImageDraw, y: int) -> int:
        d.rectangle([MARGIN, y, A4_W - MARGIN, y + 38], fill="#F1F5F9", outline="#CBD5E1")
        d.text((MARGIN + 10, y + 9), "#", fill="#334155", font=f_sm)
        d.text((MARGIN + 52, y + 9), "Product / Description", fill="#334155", font=f_sm)
        d.text((650, y + 9), "Qty", fill="#334155", font=f_sm)
        d.text((740, y + 9), "Unit", fill="#334155", font=f_sm)
        d.text((840, y + 9), "Rate", fill="#334155", font=f_sm)
        d.text((970, y + 9), "Tax%", fill="#334155", font=f_sm)
        d.text((1055, y + 9), "Amount", fill="#334155", font=f_sm)
        return y + 42

    img, d, y = new_page(True)
    y = draw_table_header(d, y)
    serial = 0

    for idx, row in enumerate(lines):
        if y > A4_H - 220:
            pages.append(img)
            img, d, y = new_page(False)
            y = draw_table_header(d, y)

        if row.get("kind") == "heading":
            d.rectangle([MARGIN, y, A4_W - MARGIN, y + 32], fill="#EFF6FF")
            d.text((MARGIN + 10, y + 6), str(row.get("name") or "")[:80], fill="#1E40AF", font=f_b)
            y += 36
            continue

        serial += 1
        if idx % 2 == 1:
            d.rectangle([MARGIN, y, A4_W - MARGIN, y + row_h], fill=theme["row_alt"])
        name = str(row.get("name") or "Item")[:48]
        if row.get("brand") and template == "showcase":
            name = f"[{row['brand']}] {name}"[:48]
        if row.get("optional"):
            name = f"(Optional) {name}"[:48]

        d.text((MARGIN + 10, y + 8), str(serial), fill="#64748B", font=f_sm)
        d.text((MARGIN + 52, y + 8), name, fill="#111827", font=f_r)
        d.text((650, y + 8), str(row.get("quantity") if row.get("quantity") is not None else "—"), fill="#111827", font=f_r)
        d.text((740, y + 8), str(row.get("unit") or "—")[:8], fill="#475569", font=f_sm)
        d.text((840, y + 8), _inr(row.get("unit_price")), fill="#111827", font=f_sm)
        d.text((970, y + 8), f"{row.get('tax_rate', 0)}%", fill="#475569", font=f_sm)
        d.text((1055, y + 8), _inr(row.get("line_total")), fill="#111827", font=f_b)
        y += row_h
        d.line([MARGIN, y, A4_W - MARGIN, y], fill="#E2E8F0")

    # Totals block
    if y > A4_H - 280:
        pages.append(img)
        img, d, y = new_page(False)
    y += 18
    d.rectangle([700, y, A4_W - MARGIN, y + 170], fill="#F8FAFC", outline="#CBD5E1")
    ty = y + 14
    for lbl, val in [
        ("Subtotal", _inr(totals.get("subtotal"))),
        ("Discounts", _inr((totals.get("line_discounts") or 0) + (totals.get("doc_discount") or 0))),
        ("Charges", _inr(totals.get("charges"))),
        ("Tax (GST)", _inr(totals.get("tax_total"))),
    ]:
        d.text((720, ty), lbl, fill="#475569", font=f_sm)
        d.text((1040, ty), val, fill="#111827", font=f_sm)
        ty += 26
    d.line([720, ty + 2, A4_W - MARGIN - 20, ty + 2], fill="#94A3B8")
    d.text((720, ty + 10), "Grand Total", fill="#0F172A", font=f_h2)
    d.text((1015, ty + 10), _inr(totals.get("grand_total")), fill="#0F172A", font=f_h2)

    # Amount in words & Terms
    words = str(totals.get("amount_in_words") or "")
    for wline in _wrap(words, 52):
        d.text((MARGIN, y + 14), wline, fill="#111827", font=f_b)
        y += 22
    if quotation.get("terms"):
        y += 12
        d.text((MARGIN, y), "Terms & Conditions:", fill="#334155", font=f_b)
        y += 22
        for tline in _wrap(str(quotation["terms"]), 60)[:4]:
            d.text((MARGIN, y), tline, fill="#64748B", font=f_sm)
            y += 20

    pages.append(img)
    total_pages = len(pages)
    for idx, p in enumerate(pages, start=1):
        pd = ImageDraw.Draw(p)
        pd.line([MARGIN, A4_H - 54, A4_W - MARGIN, A4_H - 54], fill="#E2E8F0")
        pd.text((MARGIN, A4_H - 40), "Quotation (Not a GST Tax Invoice)", fill="#64748B", font=f_sm)
        pd.text((A4_W - 180, A4_H - 40), f"Page {idx} of {total_pages}", fill="#64748B", font=f_sm)

    return _to_pdf_bytes(pages)


def render_booklet_pdf(
    booklet: dict[str, Any],
    products: list[dict[str, Any]],
    biz: dict[str, Any],
) -> bytes:
    """
    Render a multi-page A4 Product Booklet / Price List PDF across 5 templates:
    editorial, wholesale, compact_price, visual_grid, promotional.
    Strictly excludes purchase costs and margins.
    """
    template = booklet.get("template", "wholesale")
    show_prices = bool(booklet.get("show_prices", True))
    title = str(booklet.get("title") or "Product Catalogue")
    subtitle = str(booklet.get("subtitle") or "")
    brand_hex = (biz.get("branding") or {}).get("primary_color") or "#2563EB"

    f_cover = _font(42, bold=True)
    f_h2 = _font(22, bold=True)
    f_b = _font(17, bold=True)
    f_sm = _font(14, bold=False)

    pages: list[Image.Image] = []

    # Cover Page for editorial / promotional / wholesale
    if template in ("editorial", "promotional", "wholesale"):
        cover = Image.new("RGB", (A4_W, A4_H), "#0F172A" if template == "editorial" else "#FFFFFF")
        cd = ImageDraw.Draw(cover)
        fg = "#FFFFFF" if template == "editorial" else "#0F172A"
        sub_fg = "#94A3B8" if template == "editorial" else "#475569"
        cd.rectangle([0, 0, A4_W, 24], fill=brand_hex)
        cd.text((MARGIN, 240), str(biz.get("legal_name") or biz.get("name") or "OrderPilot")[:40], fill=brand_hex if template != "editorial" else "#93C5FD", font=f_h2)
        for idx, tline in enumerate(_wrap(title, 28)[:3]):
            cd.text((MARGIN, 320 + idx * 56), tline, fill=fg, font=f_cover)
        if subtitle:
            cd.text((MARGIN, 520), subtitle[:70], fill=sub_fg, font=f_h2)
        cd.text((MARGIN, A4_H - 140), f"{len(products)} Products · {'Price List Included' if show_prices else 'Technical Catalogue (No Prices)'}", fill=sub_fg, font=f_b)
        pages.append(cover)

    # Product Pages
    per_page = 28 if template == "compact_price" else 12 if template == "visual_grid" else 16
    for start in range(0, max(1, len(products)), per_page):
        chunk = products[start : start + per_page]
        p = Image.new("RGB", (A4_W, A4_H), "#FFFFFF")
        d = ImageDraw.Draw(p)
        d.rectangle([0, 0, A4_W, 76], fill="#F8FAFC")
        d.rectangle([0, 76, A4_W, 80], fill=brand_hex)
        d.text((MARGIN, 24), f"{title[:45]} — {biz.get('legal_name') or biz.get('name') or ''}"[:75], fill="#0F172A", font=f_h2)

        y = 104
        if template == "visual_grid":
            # 2-column grid
            col_w = (A4_W - MARGIN * 2 - 24) // 2
            for idx, prod in enumerate(chunk):
                cx = MARGIN + (idx % 2) * (col_w + 24)
                cy = y + (idx // 2) * 240
                d.rectangle([cx, cy, cx + col_w, cy + 216], fill="#F8FAFC", outline="#CBD5E1")
                d.text((cx + 16, cy + 18), str(prod.get("brand") or "Standard")[:24], fill=brand_hex, font=f_sm)
                for li, line in enumerate(_wrap(str(prod.get("name") or ""), 30)[:2]):
                    d.text((cx + 16, cy + 44 + li * 24), line, fill="#0F172A", font=f_b)
                d.text((cx + 16, cy + 108), f"SKU: {prod.get('sku', '')} · Unit: {prod.get('unit') or '—'}", fill="#475569", font=f_sm)
                if show_prices:
                    d.text((cx + 16, cy + 160), _inr(prod.get("list_price") if prod.get("list_price") is not None else prod.get("price")), fill="#0F172A", font=f_h2)
        else:
            # Structured table
            d.rectangle([MARGIN, y, A4_W - MARGIN, y + 38], fill="#0F172A")
            d.text((MARGIN + 12, y + 9), "SKU", fill="#FFFFFF", font=f_sm)
            d.text((220, y + 9), "Product Name", fill="#FFFFFF", font=f_sm)
            d.text((700, y + 9), "Brand", fill="#FFFFFF", font=f_sm)
            d.text((860, y + 9), "Unit", fill="#FFFFFF", font=f_sm)
            if show_prices:
                d.text((980, y + 9), "Price", fill="#FFFFFF", font=f_sm)
            y += 42
            rh = 44 if template == "compact_price" else 76
            for idx, prod in enumerate(chunk):
                if idx % 2 == 1:
                    d.rectangle([MARGIN, y, A4_W - MARGIN, y + rh], fill="#F8FAFC")
                d.text((MARGIN + 12, y + 12), str(prod.get("sku") or "")[:16], fill="#334155", font=f_sm)
                d.text((220, y + 12), str(prod.get("name") or "")[:44], fill="#111827", font=f_b)
                d.text((700, y + 12), str(prod.get("brand") or "—")[:14], fill="#475569", font=f_sm)
                d.text((860, y + 12), str(prod.get("unit") or "—")[:10], fill="#475569", font=f_sm)
                if show_prices:
                    pval = prod.get("list_price") if prod.get("list_price") is not None else prod.get("price")
                    d.text((980, y + 12), _inr(pval), fill="#0F172A", font=f_b)
                y += rh
                d.line([MARGIN, y, A4_W - MARGIN, y], fill="#E2E8F0")

        pages.append(p)

    total_pages = len(pages)
    for idx, p in enumerate(pages, start=1):
        pd = ImageDraw.Draw(p)
        pd.text((MARGIN, A4_H - 40), f"{biz.get('legal_name') or biz.get('name') or 'OrderPilot'} · Page {idx} of {total_pages}", fill="#64748B", font=f_sm)

    return _to_pdf_bytes(pages)
