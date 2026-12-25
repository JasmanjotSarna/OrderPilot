"""Searchable, selectable-text A4 vector PDF generator for Quotations and Product Booklets."""

from __future__ import annotations

import zlib
from decimal import Decimal
from typing import Any

# A4 in PDF points (72 pt/in)
PT_W, PT_H = 595.28, 841.89
MARGIN_PT = 36.0


def _hex_rgb(hx: str) -> tuple[float, float, float]:
    s = hx.strip().lstrip("#")
    if len(s) != 6:
        return (0.14, 0.36, 1.0)
    try:
        return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)
    except ValueError:
        return (0.14, 0.36, 1.0)


def _pdf_text_safe(text: Any) -> str:
    """Convert text to WinAnsi-safe ASCII/Latin-1 for standard Helvetica PDF streams."""
    s = str(text or "").replace("₹", "Rs. ").replace("—", "-").replace("–", "-").replace("…", "...")
    out = []
    for ch in s:
        if 32 <= ord(ch) <= 126 or 160 <= ord(ch) <= 255:
            if ch in ("\\", "(", ")"):
                out.append("\\" + ch)
            else:
                out.append(ch)
        else:
            out.append("?")
    return "".join(out)


def _inr(val: Any) -> str:
    if val is None:
        return "-"
    d = Decimal(str(val))
    return f"Rs. {d:,.2f}"


def _wrap(text: str, max_chars: int) -> list[str]:
    words = str(text or "").split()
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


def _safe_biz_name(biz: dict[str, Any]) -> str:
    raw = str(biz.get("legal_name") or biz.get("display_name") or biz.get("name") or "").strip()
    if not raw or any(bad in raw.lower() for bad in ("local workspace", "demo workspace", "workspace id", "test user")):
        return "OrderPilot Sample Business"
    return raw[:52]


def _paginate_balanced(items: list[Any], max_per_page: int) -> list[list[Any]]:
    if not items:
        return [[]]
    n_pages = max(1, (len(items) + max_per_page - 1) // max_per_page)
    base, rem = divmod(len(items), n_pages)
    chunks: list[list[Any]] = []
    idx = 0
    for p_idx in range(n_pages):
        take = base + (1 if p_idx < rem else 0)
        chunks.append(items[idx : idx + take])
        idx += take
    return chunks


class _VectorPage:
    def __init__(self) -> None:
        self.cmds: list[str] = []

    def rect(self, x: float, y_top: float, w: float, h: float, fill: str | None = None, stroke: str | None = None, lw: float = 0.75) -> None:
        y = PT_H - y_top - h
        parts: list[str] = []
        if fill:
            r, g, b = _hex_rgb(fill)
            parts.append(f"{r:.3f} {g:.3f} {b:.3f} rg")
        if stroke:
            r, g, b = _hex_rgb(stroke)
            parts.append(f"{lw:.2f} w {r:.3f} {g:.3f} {b:.3f} RG")
        op = "B" if (fill and stroke) else ("f" if fill else "S")
        parts.append(f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re {op}")
        self.cmds.append(" ".join(parts))

    def line(self, x1: float, y1_top: float, x2: float, y2_top: float, color: str = "#E2E6EC", lw: float = 0.75) -> None:
        r, g, b = _hex_rgb(color)
        y1 = PT_H - y1_top
        y2 = PT_H - y2_top
        self.cmds.append(f"{lw:.2f} w {r:.3f} {g:.3f} {b:.3f} RG {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    def text(self, x: float, y_top: float, txt: str, size: float = 10.0, bold: bool = False, color: str = "#101828") -> None:
        r, g, b = _hex_rgb(color)
        y = PT_H - y_top
        font_id = "F2" if bold else "F1"
        safe = _pdf_text_safe(txt)
        self.cmds.append(f"BT /{font_id} {size:.1f} Tf {r:.3f} {g:.3f} {b:.3f} rg 1 0 0 1 {x:.2f} {y:.2f} Tm ({safe}) Tj ET")


def _build_pdf(pages: list[_VectorPage]) -> bytes:
    """Assemble a valid multi-page searchable PDF 1.4 document with Flate-compressed streams."""
    objs: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objs.append(body)
        return len(objs)

    f1_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    f2_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    pages_id = add_obj(b"")  # placeholder
    page_ids: list[int] = []

    for vp in pages:
        raw_stream = "\n".join(vp.cmds).encode("latin-1", errors="replace")
        comp = zlib.compress(raw_stream)
        stream_obj = (
            f"<< /Length {len(comp)} /Filter /FlateDecode >>\nstream\n".encode("ascii")
            + comp
            + b"\nendstream"
        )
        content_id = add_obj(stream_obj)
        page_dict = (
            f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {PT_W:.2f} {PT_H:.2f}] "
            f"/Resources << /Font << /F1 {f1_id} 0 R /F2 {f2_id} 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")
        page_ids.append(add_obj(page_dict))

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii"))

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for idx, body in enumerate(objs, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root {catalog_id} 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)


def render_quotation_pdf(
    quotation: dict[str, Any],
    template: str = "executive",
) -> bytes:
    """
    Render a searchable, selectable-text A4 Quotation PDF.
    Strictly excludes purchase costs, margins, and internal notes.
    """
    biz = quotation.get("business_snapshot") or {}
    cust = quotation.get("customer_snapshot") or {}
    totals = quotation.get("totals") or {}
    lines = quotation.get("lines") or []
    biz_name = _safe_biz_name(biz)
    brand_color = (biz.get("branding") or {}).get("primary_color") or "#245BFF"
    header_bg = "#F8FAFC" if template == "modern" else "#0F172A"
    header_fg = "#0F172A" if template == "modern" else "#FFFFFF"
    row_h = 20.0 if template == "compact_trade" else 25.0

    pages: list[_VectorPage] = []

    def start_page(first: bool) -> tuple[_VectorPage, float]:
        vp = _VectorPage()
        if first:
            vp.rect(0, 0, PT_W, 74, fill=header_bg)
            vp.rect(0, 74, PT_W, 3, fill=brand_color)
            vp.text(MARGIN_PT, 34, biz_name, size=17, bold=True, color=header_fg)
            sub_parts = [x for x in (biz.get("phone"), biz.get("email"), f"GSTIN: {biz['gstin']}" if biz.get("gstin") else None) if x]
            if sub_parts:
                vp.text(MARGIN_PT, 54, " | ".join(sub_parts)[:85], size=8.5, color=header_fg)
            vp.text(PT_W - 150, 34, "QUOTATION", size=14, bold=True, color=header_fg)
            vp.text(PT_W - 150, 52, str(quotation.get("number") or ""), size=10, bold=True, color=header_fg)

            vp.rect(MARGIN_PT, 92, PT_W - 2 * MARGIN_PT, 64, fill="#F8FAFC", stroke="#E2E6EC")
            vp.text(MARGIN_PT + 12, 110, "To: " + str(cust.get("name") or "Customer"), size=10.5, bold=True)
            if cust.get("address"):
                vp.text(MARGIN_PT + 12, 126, str(cust["address"])[:65], size=8.5, color="#526071")
            vp.text(PT_W - 185, 110, f"Date: {str(quotation.get('created') or '')[:10]}", size=9)
            vp.text(PT_W - 185, 126, f"Valid until: {str(quotation.get('valid_until') or '-')[:10]}", size=9)
            y = 172.0
        else:
            vp.text(MARGIN_PT, 32, f"{biz_name} - Quotation {quotation.get('number') or ''}", size=10, bold=True)
            vp.line(MARGIN_PT, 42, PT_W - MARGIN_PT, 42, color=brand_color, lw=1.2)
            y = 58.0

        vp.rect(MARGIN_PT, y, PT_W - 2 * MARGIN_PT, 22, fill="#0F172A")
        vp.text(MARGIN_PT + 8, y + 14, "#", size=8.5, bold=True, color="#FFFFFF")
        vp.text(MARGIN_PT + 32, y + 14, "Description", size=8.5, bold=True, color="#FFFFFF")
        vp.text(320, y + 14, "Qty", size=8.5, bold=True, color="#FFFFFF")
        vp.text(370, y + 14, "Rate", size=8.5, bold=True, color="#FFFFFF")
        vp.text(445, y + 14, "GST", size=8.5, bold=True, color="#FFFFFF")
        vp.text(490, y + 14, "Amount", size=8.5, bold=True, color="#FFFFFF")
        return vp, y + 24.0

    vp, y = start_page(True)
    for idx, row in enumerate(lines, start=1):
        if y > PT_H - 135:
            pages.append(vp)
            vp, y = start_page(False)
        if idx % 2 == 0:
            vp.rect(MARGIN_PT, y, PT_W - 2 * MARGIN_PT, row_h, fill="#F8FAFC")
        vp.text(MARGIN_PT + 8, y + 15, str(idx), size=8.5, color="#526071")
        vp.text(MARGIN_PT + 32, y + 15, str(row.get("name") or "")[:44], size=9, bold=True)
        vp.text(320, y + 15, f"{row.get('quantity') or 0} {row.get('unit') or ''}".strip()[:12], size=8.5)
        vp.text(370, y + 15, _inr(row.get("unit_price")), size=8.5)
        vp.text(445, y + 15, f"{row.get('tax_rate', 0)}%", size=8.5, color="#526071")
        vp.text(490, y + 15, _inr(row.get("line_total")), size=9, bold=True)
        y += row_h
        vp.line(MARGIN_PT, y, PT_W - MARGIN_PT, y, color="#E2E6EC")

    if y > PT_H - 150:
        pages.append(vp)
        vp, y = start_page(False)
    y += 12
    vp.rect(340, y, PT_W - MARGIN_PT - 340, 96, fill="#F8FAFC", stroke="#CBD5E1")
    ty = y + 16
    for lbl, val in [
        ("Subtotal", _inr(totals.get("subtotal"))),
        ("Discounts", _inr((totals.get("line_discounts") or 0) + (totals.get("doc_discount") or 0))),
        ("Charges", _inr(totals.get("charges"))),
        ("Tax (GST)", _inr(totals.get("tax_total"))),
    ]:
        vp.text(352, ty, lbl, size=8.5, color="#526071")
        vp.text(480, ty, val, size=8.5)
        ty += 15
    vp.line(352, ty, PT_W - MARGIN_PT - 12, ty, color="#94A3B8")
    vp.text(352, ty + 14, "Grand Total", size=10.5, bold=True)
    vp.text(475, ty + 14, _inr(totals.get("grand_total")), size=10.5, bold=True)

    words = str(totals.get("amount_in_words") or "")
    wy = y + 16
    for wline in _wrap(words, 48)[:2]:
        vp.text(MARGIN_PT, wy, wline, size=9, bold=True)
        wy += 14
    if quotation.get("terms"):
        wy += 6
        vp.text(MARGIN_PT, wy, "Terms & Conditions:", size=8.5, bold=True)
        wy += 12
        for tline in _wrap(str(quotation["terms"]), 55)[:3]:
            vp.text(MARGIN_PT, wy, tline, size=8, color="#526071")
            wy += 11

    pages.append(vp)
    total_pages = len(pages)
    for idx, p in enumerate(pages, start=1):
        p.line(MARGIN_PT, PT_H - 36, PT_W - MARGIN_PT, PT_H - 36, color="#E2E6EC")
        p.text(MARGIN_PT, PT_H - 22, "Quotation (Not a GST Tax Invoice)", size=8, color="#526071")
        p.text(PT_W - 95, PT_H - 22, f"Page {idx} of {total_pages}", size=8, color="#526071")

    return _build_pdf(pages)


def render_booklet_pdf(
    booklet: dict[str, Any],
    products: list[dict[str, Any]],
    biz: dict[str, Any],
) -> bytes:
    """
    Render a searchable, selectable-text A4 Product Booklet / Price List PDF
    with balanced pagination across 6 template styles.
    Strictly excludes purchase costs, margins, and internal workspace labels.
    """
    raw_tpl = str(booklet.get("template") or "wholesale")
    tpl_map = {
        "executive_minimal": "executive_minimal",
        "modern_corporate": "modern_corporate",
        "visual_catalogue": "visual_grid",
        "wholesale_price": "compact_price",
        "premium_editorial": "editorial",
        "ink_saving": "ink_saving",
    }
    template = tpl_map.get(raw_tpl, raw_tpl)
    show_prices = bool(booklet.get("show_prices", True))
    title = str(booklet.get("title") or "Product Catalogue")
    subtitle = str(booklet.get("subtitle") or "Wholesale & Project Supply")
    biz_name = _safe_biz_name(biz)
    brand_hex = "#101828" if template == "ink_saving" else ((biz.get("branding") or {}).get("primary_color") or "#245BFF")

    sorted_prods = sorted(products, key=lambda x: (str(x.get("brand") or "Standard").lower(), str(x.get("name") or "").lower()))
    brands = sorted({str(p.get("brand") or "Standard") for p in sorted_prods})

    pages: list[_VectorPage] = []

    if template in ("editorial", "promotional", "wholesale", "modern_corporate"):
        dark_cover = template == "editorial"
        cover = _VectorPage()
        if dark_cover:
            cover.rect(0, 0, PT_W, PT_H, fill="#0B1220")
        fg = "#FFFFFF" if dark_cover else "#101828"
        sub_fg = "#94A3B8" if dark_cover else "#526071"
        card_bg = "#141D2F" if dark_cover else "#F7F8FA"
        card_border = "#243047" if dark_cover else "#E2E6EC"

        cover.rect(0, 0, PT_W, 14, fill=brand_hex)
        cover.text(MARGIN_PT, 90, biz_name.upper(), size=11, bold=True, color="#93C5FD" if dark_cover else brand_hex)
        for idx, tline in enumerate(_wrap(title, 28)[:3]):
            cover.text(MARGIN_PT, 132 + idx * 30, tline, size=24, bold=True, color=fg)
        if subtitle:
            cover.text(MARGIN_PT, 232, subtitle[:72], size=12, bold=True, color=sub_fg)

        cover.rect(MARGIN_PT, 280, PT_W - 2 * MARGIN_PT, 160, fill=card_bg, stroke=card_border, lw=1.0)
        cover.text(MARGIN_PT + 18, 308, "CATALOGUE OVERVIEW", size=8.5, bold=True, color=sub_fg)
        cover.text(MARGIN_PT + 18, 332, f"{len(sorted_prods)} Verified Products across {len(brands)} Brands", size=13, bold=True, color=fg)
        cover.text(
            MARGIN_PT + 18,
            356,
            "Price List Included (INR)" if show_prices else "Technical Specification Catalogue (Price-Free)",
            size=10,
            bold=True,
            color=sub_fg,
        )
        brand_preview = ", ".join(brands[:8]) + ("..." if len(brands) > 8 else "")
        for bi, bline in enumerate(_wrap(f"Brands: {brand_preview}", 68)[:3]):
            cover.text(MARGIN_PT + 18, 386 + bi * 15, bline, size=9, color=sub_fg)

        contact_parts = [x for x in (biz.get("phone"), biz.get("email"), f"GSTIN: {biz['gstin']}" if biz.get("gstin") else None) if x]
        if contact_parts:
            cover.text(MARGIN_PT, PT_H - 72, " | ".join(contact_parts)[:90], size=8.5, color=sub_fg)
        pages.append(cover)

    max_per_page = (
        28 if template in ("compact_price", "ink_saving")
        else 10 if template == "visual_grid"
        else 20
    )
    chunks = _paginate_balanced(sorted_prods, max_per_page)

    for chunk in chunks:
        vp = _VectorPage()
        if template != "ink_saving":
            vp.rect(0, 0, PT_W, 40, fill="#F8FAFC")
            vp.rect(0, 40, PT_W, 2.5, fill=brand_hex)
        else:
            vp.line(MARGIN_PT, 40, PT_W - MARGIN_PT, 40, color="#101828", lw=1.2)
        vp.text(MARGIN_PT, 26, f"{title[:42]} - {biz_name}"[:75], size=11, bold=True)

        y = 56.0
        if template == "visual_grid":
            col_w = (PT_W - 2 * MARGIN_PT - 14) / 2
            for idx, prod in enumerate(chunk):
                cx = MARGIN_PT + (idx % 2) * (col_w + 14)
                cy = y + (idx // 2) * 140
                vp.rect(cx, cy, col_w, 126, fill="#F8FAFC", stroke="#CBD5E1")
                vp.text(cx + 10, cy + 18, str(prod.get("brand") or "Standard")[:26], size=8, bold=True, color=brand_hex)
                for li, line in enumerate(_wrap(str(prod.get("name") or ""), 32)[:2]):
                    vp.text(cx + 10, cy + 36 + li * 13, line, size=9.5, bold=True)
                vp.text(cx + 10, cy + 72, f"SKU: {prod.get('sku', '')} | Unit: {prod.get('unit') or '-'}", size=8, color="#526071")
                if show_prices:
                    pval = prod.get("list_price") if prod.get("list_price") is not None else prod.get("price")
                    vp.text(cx + 10, cy + 102, _inr(pval), size=11, bold=True)
        else:
            hdr_fill = "#FFFFFF" if template == "ink_saving" else "#0F172A"
            hdr_txt = "#101828" if template == "ink_saving" else "#FFFFFF"
            vp.rect(MARGIN_PT, y, PT_W - 2 * MARGIN_PT, 22, fill=hdr_fill, stroke="#101828" if template == "ink_saving" else None)
            vp.text(MARGIN_PT + 8, y + 14, "SKU", size=8.5, bold=True, color=hdr_txt)
            vp.text(120, y + 14, "Product Name", size=8.5, bold=True, color=hdr_txt)
            vp.text(365, y + 14, "Brand", size=8.5, bold=True, color=hdr_txt)
            vp.text(440, y + 14, "Unit", size=8.5, bold=True, color=hdr_txt)
            if show_prices:
                vp.text(490, y + 14, "Price", size=8.5, bold=True, color=hdr_txt)
            y += 24
            rh = 24.0 if template in ("compact_price", "ink_saving") else 32.0
            for idx, prod in enumerate(chunk):
                if idx % 2 == 1 and template != "ink_saving":
                    vp.rect(MARGIN_PT, y, PT_W - 2 * MARGIN_PT, rh, fill="#F8FAFC")
                vp.text(MARGIN_PT + 8, y + 15, str(prod.get("sku") or "")[:14], size=8, color="#334155")
                vp.text(120, y + 15, str(prod.get("name") or "")[:44], size=8.5, bold=True)
                vp.text(365, y + 15, str(prod.get("brand") or "-")[:12], size=8, color="#526071")
                vp.text(440, y + 15, str(prod.get("unit") or "-")[:8], size=8, color="#526071")
                if show_prices:
                    pval = prod.get("list_price") if prod.get("list_price") is not None else prod.get("price")
                    vp.text(490, y + 15, _inr(pval), size=8.5, bold=True)
                y += rh
                vp.line(MARGIN_PT, y, PT_W - MARGIN_PT, y, color="#E2E6EC")

        pages.append(vp)

    total_pages = len(pages)
    for idx, p in enumerate(pages, start=1):
        p.line(MARGIN_PT, PT_H - 36, PT_W - MARGIN_PT, PT_H - 36, color="#E2E6EC")
        p.text(MARGIN_PT, PT_H - 22, f"{biz_name} | Page {idx} of {total_pages}", size=8, color="#526071")

    return _build_pdf(pages)
