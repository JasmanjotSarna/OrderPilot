"""Deterministic Decimal quotation calculation engine, Indian amount-in-words, and private margin calculator."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

Q2 = Decimal("0.01")
HUNDRED = Decimal(100)


def d2(val: Any) -> Decimal:
    return Decimal(str(val)).quantize(Q2, rounding=ROUND_HALF_UP)


def _to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]
_TENS = [
    "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety",
]


def _two_digits(n: int) -> str:
    if n < 20:
        return _ONES[n]
    return (_TENS[n // 10] + (" " + _ONES[n % 10] if n % 10 else "")).strip()


def _three_digits(n: int) -> str:
    if n < 100:
        return _two_digits(n)
    rem = n % 100
    return (_ONES[n // 100] + " Hundred" + (" " + _two_digits(rem) if rem else "")).strip()


def indian_amount_in_words(amount: Decimal) -> str:
    """Convert a non-negative Decimal INR amount to Indian Rupees/Paise words."""
    amt = d2(max(Decimal(0), amount))
    rupees = int(amt)
    paise = int(((amt - Decimal(rupees)) * HUNDRED).quantize(Decimal(1), rounding=ROUND_HALF_UP))

    if rupees == 0 and paise == 0:
        return "Rupees Zero Only"

    parts: list[str] = []
    crore = rupees // 10_000_000
    rupees %= 10_000_000
    lakh = rupees // 100_000
    rupees %= 100_000
    thousand = rupees // 1_000
    rupees %= 1_000

    if crore:
        parts.append(f"{_three_digits(crore)} Crore")
    if lakh:
        parts.append(f"{_two_digits(lakh)} Lakh")
    if thousand:
        parts.append(f"{_two_digits(thousand)} Thousand")
    if rupees:
        parts.append(_three_digits(rupees))

    words = "Rupees " + " ".join(parts) if parts else "Rupees Zero"
    if paise:
        words += f" and {_two_digits(paise)} Paise"
    return words + " Only"


def calculate_quotation(
    lines: list[dict[str, Any]],
    *,
    tax_inclusive: bool = False,
    doc_discount_pct: Any = 0,
    doc_discount_fixed: Any = 0,
    freight: Any = 0,
    packing: Any = 0,
    insurance: Any = 0,
    other_charges: Any = 0,
) -> dict[str, Any]:
    """
    Centralized Decimal calculation engine.
    Calculation order:
      1. Line gross = qty * unit_price (skip optional/heading lines or missing price)
      2. Line net = max(0, line_gross - pct_discount - fixed_discount)
      3. Document-level discount applied to taxable/net subtotal
      4. Additional charges (freight, packing, insurance, other)
      5. Tax per line (extracted if tax_inclusive, added if tax_exclusive)
      6. Grand total = net_after_doc_discount + charges + tax_added
    """
    d_pct = _to_dec(doc_discount_pct)
    d_fix = _to_dec(doc_discount_fixed)
    if d_pct < 0 or d_pct > HUNDRED:
        raise ValueError("Document discount % must be between 0 and 100")
    if d_fix < 0:
        raise ValueError("Document fixed discount cannot be negative")

    ch_freight = _to_dec(freight)
    ch_packing = _to_dec(packing)
    ch_ins = _to_dec(insurance)
    ch_other = _to_dec(other_charges)
    if any(x < 0 for x in (ch_freight, ch_packing, ch_ins, ch_other)):
        raise ValueError("Additional charges cannot be negative")

    subtotal = Decimal(0)
    line_discounts_total = Decimal(0)
    tax_total = Decimal(0)
    missing_price_count = 0
    computed_lines: list[dict[str, Any]] = []

    for row in lines:
        kind = row.get("kind", "item")
        if kind == "heading":
            computed_lines.append({**row, "line_subtotal": None, "line_tax": None, "line_total": None})
            continue
        qty = _to_dec(row.get("quantity"), "0") if row.get("quantity") is not None else None
        price = _to_dec(row.get("unit_price"), "0") if row.get("unit_price") is not None else None
        if qty is not None and qty < 0:
            raise ValueError("Quantity cannot be negative")
        if price is not None and price < 0:
            raise ValueError("Unit price cannot be negative")

        disc_pct = _to_dec(row.get("discount_pct"), "0")
        disc_fix = _to_dec(row.get("discount_fixed"), "0")
        if disc_pct < 0 or disc_pct > HUNDRED or disc_fix < 0:
            raise ValueError("Invalid line discount")

        gst_pct = _to_dec(row.get("tax_rate"), "0")
        if gst_pct < 0 or gst_pct > Decimal(28):
            raise ValueError("Tax rate must be between 0 and 28")

        if qty is None or price is None:
            missing_price_count += 1
            computed_lines.append({**row, "line_subtotal": None, "line_tax": None, "line_total": None})
            continue

        if row.get("optional"):
            computed_lines.append({**row, "line_subtotal": 0.0, "line_tax": 0.0, "line_total": 0.0})
            continue

        gross = d2(qty * price)
        pct_amt = d2(gross * disc_pct / HUNDRED)
        disc_amt = min(gross, pct_amt + d2(disc_fix))
        net = d2(gross - disc_amt)

        if tax_inclusive and gst_pct > 0:
            base = d2(net * HUNDRED / (HUNDRED + gst_pct))
            line_tax = d2(net - base)
            line_sub = base
            line_total = net
        else:
            line_sub = net
            line_tax = d2(net * gst_pct / HUNDRED)
            line_total = d2(net + line_tax)

        subtotal += line_sub
        line_discounts_total += disc_amt
        tax_total += line_tax
        computed_lines.append(
            {
                **row,
                "line_subtotal": float(line_sub),
                "line_tax": float(line_tax),
                "line_total": float(line_total),
            }
        )

    doc_disc_amt = min(subtotal, d2(subtotal * d_pct / HUNDRED) + d2(d_fix))
    taxable_after_doc = d2(subtotal - doc_disc_amt)
    charges_total = d2(ch_freight + ch_packing + ch_ins + ch_other)
    # Scale tax proportionally if doc discount was applied on tax-exclusive lines
    if subtotal > 0 and doc_disc_amt > 0 and not tax_inclusive:
        ratio = taxable_after_doc / subtotal
        tax_total = d2(tax_total * ratio)
    grand_total = d2(taxable_after_doc + charges_total + tax_total)

    return {
        "lines": computed_lines,
        "totals": {
            "subtotal": float(d2(subtotal)),
            "line_discounts": float(d2(line_discounts_total)),
            "doc_discount": float(d2(doc_disc_amt)),
            "charges": float(charges_total),
            "tax_total": float(d2(tax_total)),
            "grand_total": float(grand_total),
            "amount_in_words": indian_amount_in_words(grand_total),
            "missing_price_count": missing_price_count,
            "complete": missing_price_count == 0,
        },
    }


def calculate_margin(
    lines: list[dict[str, Any]],
    purchase_costs: dict[int, float | None],
    target_margin_pct: float = 15.0,
    doc_discount_pct: Any = 0,
    doc_discount_fixed: Any = 0,
) -> dict[str, Any]:
    """Private owner/manager-only profitability calculator. Never expose in customer PDFs."""
    net_selling = Decimal(0)
    total_selling_all = Decimal(0)
    total_cost = Decimal(0)
    priced_items = 0
    cost_known_items = 0

    for row in lines:
        if row.get("kind") == "heading" or row.get("optional"):
            continue
        sub = row.get("line_subtotal")
        qty = row.get("quantity")
        pid = row.get("product_id")
        if sub is None or qty is None:
            continue
        priced_items += 1
        sub_dec = _to_dec(sub)
        total_selling_all += sub_dec
        cost = purchase_costs.get(pid) if pid is not None else None
        if cost is not None:
            cost_known_items += 1
            net_selling += sub_dec
            total_cost += d2(_to_dec(qty) * _to_dec(cost))

    d_pct = _to_dec(doc_discount_pct)
    d_fix = _to_dec(doc_discount_fixed)
    if total_selling_all > 0 and (d_pct > 0 or d_fix > 0):
        doc_disc = min(
            total_selling_all,
            d2(total_selling_all * d_pct / HUNDRED) + d2(d_fix),
        )
        ratio = (total_selling_all - doc_disc) / total_selling_all
        net_selling = d2(net_selling * ratio)

    gross_profit = d2(net_selling - total_cost)
    margin_pct = (
        float(d2(gross_profit * HUNDRED / net_selling)) if net_selling > 0 else None
    )
    markup_pct = (
        float(d2(gross_profit * HUNDRED / total_cost)) if total_cost > 0 else None
    )
    t_margin = Decimal(str(target_margin_pct))
    suggested_revenue = (
        float(d2(total_cost / (Decimal(1) - t_margin / HUNDRED)))
        if total_cost > 0 and Decimal(0) <= t_margin < HUNDRED
        else None
    )
    return {
        "net_selling_for_costed": float(d2(net_selling)),
        "total_known_cost": float(d2(total_cost)),
        "gross_profit": float(gross_profit),
        "gross_margin_pct": margin_pct,
        "markup_pct": markup_pct,
        "cost_coverage": f"Purchase costs available for {cost_known_items} of {priced_items} priced items",
        "cost_known_items": cost_known_items,
        "priced_items": priced_items,
        "low_margin_warning": margin_pct is not None and margin_pct < target_margin_pct,
        "suggested_selling_for_target": suggested_revenue,
    }
