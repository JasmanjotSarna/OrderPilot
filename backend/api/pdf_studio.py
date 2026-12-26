"""Shared A4 document layout with embedded Bitstream Vera (ReportLab distribution)."""

import re
from io import BytesIO
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from api.finance import d2

for font, file in (("Vera", "Vera.ttf"), ("VeraBold", "VeraBd.ttf")):
    pdfmetrics.registerFont(
        TTFont(font, str(Path(reportlab.__file__).parent / "fonts" / file))
    )


def _inr(value):
    if value is None:
        return "-"
    whole, fraction = f"{d2(value):.2f}".split(".")
    prefix = whole[:-3]
    groups = []
    while prefix:
        groups.insert(0, prefix[-2:])
        prefix = prefix[:-2]
    return "INR " + ",".join([*groups, whole[-3:]]) + "." + fraction


def _safe_biz_name(biz: dict[str, Any]) -> str:
    raw = str(
        biz.get("legal_name") or biz.get("display_name") or biz.get("name") or ""
    ).strip()
    if not raw or any(
        bad in raw.lower()
        for bad in ("local workspace", "demo workspace", "workspace id", "test user")
    ):
        return "OrderPilot Sample Business"
    return raw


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


def _text(value, size=9, bold=False, color="#172338", right=False):
    style = ParagraphStyle(
        "cell",
        fontName="VeraBold" if bold else "Vera",
        fontSize=size,
        leading=size * 1.4,
        textColor=colors.HexColor(color),
        alignment=2 if right else 0,
    )
    return Paragraph(
        escape(str(value if value is not None else "-")).replace("\n", "<br/>"), style
    )


def _document(biz, title, subtitle, template, headings, widths, rows, tail=None):
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=34,
        rightMargin=34,
        topMargin=66,
        bottomMargin=54,
        title=title,
    )
    accent = str((biz.get("branding") or {}).get("primary_color", ""))
    if not re.fullmatch("#[a-fA-F0-9]{6}", accent):
        accent = "#245BFF"
    ink = template in ("ink_saving", "compact_trade")
    if ink:
        accent = "#172338"
    name = _safe_biz_name(biz)

    def frame(canvas, doc):
        canvas.setFillColor(colors.HexColor(accent))
        canvas.rect(40, 798, 5, 16, fill=1, stroke=0)
        canvas.setFont(
            "VeraBold", min(11, 480 / pdfmetrics.stringWidth(name, "VeraBold", 1))
        )
        canvas.drawString(53, 801, name)
        canvas.setFont("Vera", 8)
        canvas.drawString(
            40,
            26,
            "   /   ".join(
                str(biz[k]) for k in ("phone", "email", "gstin") if biz.get(k)
            ),
        )
        canvas.drawRightString(554, 26, f"Page {doc.page}")

    story = [
        _text(title, 21, True, accent),
        Spacer(1, 5),
        _text(subtitle, 10),
        Spacer(1, 16),
    ]
    if template == "wholesale" and len(rows) > 20:
        story.extend(
            [
                _text(f"{len(rows)} products", 14, True),
                Spacer(1, 16),
                _text("Product index", 11, True),
                *[
                    _text(
                        f"{block[0][0]}   -   {block[-1][0]}     /     {len(block)} items",
                        10,
                    )
                    for block in _paginate_balanced(
                        rows, max(20, (len(rows) + 19) // 20)
                    )
                ],
                PageBreak(),
            ]
        )
    capacity = {
        "wholesale": 20,
        "premium_editorial": 16,
        "visual_catalogue": 10,
        "visual_grid": 10,
        "compact_price": 29,
        "ink_saving": 28,
        "wholesale_price": 27,
    }.get(template, 22)
    for i, block in enumerate(_paginate_balanced(rows, capacity)):
        if i:
            story.append(PageBreak())
        if template in {"visual_catalogue", "visual_grid"} and block:
            cards = []
            for row in block:
                sku, name, brand, unit, *rate = row
                cards.append(
                    [
                        _text(brand or "Product", 9, True, accent),
                        Spacer(1, 6),
                        _text(name, 12, True),
                        Spacer(1, 6),
                        _text(sku, 8),
                        _text(
                            "   /   ".join([unit or "-", *rate]), 9, True, right=True
                        ),
                    ]
                )
            if len(cards) % 2:
                cards.append([])
            grid = Table(
                [cards[n : n + 2] for n in range(0, len(cards), 2)],
                colWidths=[256, 256],
                splitInRow=1,
            )
            grid.setStyle(
                TableStyle(
                    [
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D9E1E9")),
                        ("LINEABOVE", (0, 0), (-1, 0), 2, colors.HexColor(accent)),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        *[
                            (side + "PADDING", (0, 0), (-1, -1), 14)
                            for side in ("LEFT", "RIGHT", "TOP", "BOTTOM")
                        ],
                    ]
                )
            )
            story.append(grid)
            continue
        bg = (
            "#FFFFFF"
            if ink
            else accent
            if template in ("modern_corporate", "modern", "visual_catalogue")
            else "#172338"
        )
        data = [
            [
                _text(
                    h, 8, True, "#172338" if ink else "#FFFFFF", j == len(headings) - 1
                )
                for j, h in enumerate(headings)
            ]
        ]
        for row in block:
            data.append(
                [
                    _text(
                        v, 9 if capacity <= 20 else 8, j == 1, right=j == len(row) - 1
                    )
                    for j, v in enumerate(row)
                ]
            )
        gap = 8 if capacity <= 22 else 5
        table = Table(data, colWidths=widths, repeatRows=1, splitInRow=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(bg)),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [
                            colors.white,
                            colors.white if ink else colors.HexColor("#F3F6FA"),
                        ],
                    ),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9E1E9")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), gap),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), gap),
                ]
            )
        )
        story.append(table)
    story.extend(tail or [])
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    return buf.getvalue()


def render_booklet_pdf(booklet, products, biz):
    prices = booklet.get("show_prices", True)
    rows = [
        [
            p.get("sku"),
            p.get("name"),
            p.get("brand"),
            p.get("unit"),
            *([_inr(p.get("list_price", p.get("price")))] if prices else []),
        ]
        for p in products
    ]
    subtitle = f"{len(rows)} products   /   {booklet.get('subtitle') or 'Catalogue'}"
    customer = booklet.get("customer_snapshot") or {}
    if customer.get("name"):
        subtitle += "   /   Prepared for " + customer["name"]
    return _document(
        biz,
        booklet["title"],
        subtitle,
        booklet.get("template"),
        ["SKU", "Product", "Brand", "Unit"] + (["Rate"] if prices else []),
        [83, 190, 86, 49, 105] if prices else [95, 250, 105, 63],
        rows,
    )


def render_quotation_pdf(quotation, template="executive"):
    q = quotation
    c = q.get("customer_snapshot") or {}
    t = q["totals"]
    subtitle = "   /   ".join(
        str(v)
        for v in (
            c.get("name"),
            c.get("address"),
            c.get("phone"),
            q.get("subject"),
            str(q.get("created") or "")[:10],
            "Valid until " + str(q["valid_until"]) if q.get("valid_until") else "",
        )
        if v
    )
    rows = []
    for r in q["lines"]:
        if r.get("kind") == "heading":
            rows.append(["", r["name"], "", "", ""])
            continue
        detail = r["name"] + (" (optional)" if r.get("optional") else "")
        if r.get("discount_pct") or r.get("discount_fixed"):
            detail += f"  Discount {r.get('discount_pct') or 0}% + {_inr(r.get('discount_fixed') or 0)}"
        rows.append(
            [
                r.get("sku"),
                detail,
                f"{r['quantity'] if r.get('quantity') is not None else '-'} {r.get('unit') or ''}",
                _inr(r.get("unit_price")),
                _inr(r.get("line_total")),
            ]
        )
    totals = [Spacer(1, 14)]
    for label, key in (
        ("Subtotal", "subtotal"),
        ("Document discount", "doc_discount"),
        ("Tax", "tax_total"),
        ("Charges", "charges"),
        ("Total" if t.get("complete") else "Partial total", "grand_total"),
    ):
        totals.append(
            _text(
                label + "     " + _inr(t.get(key)), 10, key == "grand_total", right=True
            )
        )
    totals.extend([Spacer(1, 8), _text(t.get("amount_in_words"), 9, True)])
    tail = [KeepTogether(totals)]
    if q.get("terms"):
        tail.extend([Spacer(1, 14), _text("Terms", 10, True), _text(q["terms"])])
    return _document(
        q["business_snapshot"],
        "Quotation " + q["number"],
        subtitle,
        template,
        ["SKU", "Description", "Quantity", "Rate", "Amount"],
        [65, 170, 68, 100, 110],
        rows,
        tail,
    )
