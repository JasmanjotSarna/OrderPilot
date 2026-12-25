"""Product UX APIs: analytics, customer profiles, duplicate detection, revisions, clarifications, and PDF confirmation."""

from __future__ import annotations

import io
from collections import Counter
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from PIL import Image, ImageDraw, ImageFont
from pydantic import Field
from rapidfuzz.fuzz import token_sort_ratio
from sqlalchemy import func

from api import main as m


class CustomerUpdate(m.Input):
    contact_person: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=60)
    email: str | None = Field(default=None, max_length=200)
    address: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=1000)


class DuplicateCheck(m.Input):
    customer: str | None = Field(default=None, max_length=200)
    raw: str = Field(min_length=1, max_length=12000)


class ClarificationRequest(m.Input):
    language: Literal["hinglish", "hindi", "english"] = "hinglish"
    tone: Literal["friendly", "professional"] = "friendly"


class RevisionRequest(m.Input):
    raw: str | None = Field(default=None, max_length=12000)


def _line_amount(line: dict) -> float | None:
    p = line.get("product")
    qty = line.get("quantity")
    if not p or qty is None or p.get("price") is None:
        return None
    p_unit = (p.get("unit") or "").strip().lower()
    l_unit = (line.get("unit") or "").strip().lower()
    if p_unit and l_unit and p_unit != l_unit:
        return None
    return round(float(qty) * float(p["price"]), 2)


def _order_value(order: m.Order) -> tuple[float, bool]:
    total = 0.0
    complete = True
    for line in order.lines:
        amt = _line_amount(line)
        if amt is None:
            complete = False
        else:
            total += amt
    return round(total, 2), complete


def build_confirmation_pdf(
    business_name: str, order: m.Order, customer: m.Customer | None
) -> bytes:
    """Render an A4 Order Confirmation PDF (clearly marked NOT a Tax Invoice)."""
    w, h = 1240, 1754  # A4 at 150 DPI
    img = Image.new("RGB", (w, h), "#FFFFFF")
    draw = ImageDraw.Draw(img)
    font_sm = ImageFont.load_default(size=18)
    font_lg = ImageFont.load_default(size=32)
    font_md = ImageFont.load_default(size=24)

    # Header band
    draw.rectangle([0, 0, w, 140], fill="#0F172A")
    draw.text((60, 36), business_name[:50], fill="#FFFFFF", font=font_lg)
    draw.text(
        (60, 86),
        "ORDER CONFIRMATION (NOT A TAX INVOICE)",
        fill="#93C5FD",
        font=font_md,
    )
    ref_code = ("DEMO-" if order.demo else "") + f"OP-{order.id:04}"
    draw.text((w - 340, 42), f"Ref: {ref_code}", fill="#FFFFFF", font=font_md)
    draw.text((w - 340, 84), f"Status: {order.status}", fill="#E2E8F0", font=font_sm)

    # Customer & Order meta
    y = 180
    draw.text((60, y), f"Customer: {customer.name if customer else 'Walk-in / Unspecified'}", fill="#111827", font=font_md)
    draw.text((w - 340, y), f"Date: {order.created[:10]}", fill="#64748B", font=font_sm)
    y += 38
    if customer and (customer.phone or customer.address):
        meta = " · ".join(x for x in (customer.contact_person, customer.phone, customer.address) if x)
        draw.text((60, y), meta[:95], fill="#64748B", font=font_sm)
        y += 34

    # Table header
    y += 20
    draw.rectangle([60, y, w - 60, y + 48], fill="#F1F5F9", outline="#CBD5E1")
    draw.text((76, y + 12), "#", fill="#334155", font=font_sm)
    draw.text((130, y + 12), "Product / Description", fill="#334155", font=font_sm)
    draw.text((700, y + 12), "Qty", fill="#334155", font=font_sm)
    draw.text((810, y + 12), "Unit", fill="#334155", font=font_sm)
    draw.text((930, y + 12), "Rate (INR)", fill="#334155", font=font_sm)
    draw.text((1080, y + 12), "Amount", fill="#334155", font=font_sm)
    y += 56

    total_amt = 0.0
    priced_complete = True
    for idx, line in enumerate(order.lines[:28], start=1):
        p = line.get("product") or {}
        name = str(p.get("name") or line.get("source") or "Item")[:48]
        qty = line.get("quantity")
        unit = str(line.get("unit") or "-")[:10]
        rate = p.get("price")
        amt = _line_amount(line)
        if amt is None:
            priced_complete = False
        else:
            total_amt += amt
        draw.text((76, y + 6), str(idx), fill="#64748B", font=font_sm)
        draw.text((130, y + 6), name, fill="#111827", font=font_sm)
        draw.text((700, y + 6), str(qty if qty is not None else "-"), fill="#111827", font=font_sm)
        draw.text((810, y + 6), unit, fill="#111827", font=font_sm)
        draw.text((930, y + 6), f"{rate:.2f}" if rate is not None else "-", fill="#64748B", font=font_sm)
        draw.text((1080, y + 6), f"{amt:.2f}" if amt is not None else "-", fill="#111827", font=font_sm)
        y += 42
        draw.line([60, y, w - 60, y], fill="#E2E8F0")

    y += 30
    total_label = (
        f"Verified Total: INR {total_amt:,.2f}"
        if priced_complete
        else f"Partial Verified Total: INR {total_amt:,.2f} (Some items quantity-only)"
    )
    draw.text((60, y), total_label, fill="#0F172A", font=font_md)
    y += 44
    draw.text(
        (60, y),
        "Note: This is an order confirmation summary, not a GST tax invoice.",
        fill="#64748B",
        font=font_sm,
    )

    out = io.BytesIO()
    img.save(out, format="PDF", resolution=150.0)
    return out.getvalue()


def register(app: FastAPI) -> None:
    @app.get("/analytics/summary")
    def analytics_summary(db: m.DB):
        orders = list(
            db.scalars(
                m.scoped(db, m.Order).order_by(m.Order.id.desc()).limit(500)
            )
        )
        cust_names = {
            c.id: c.name for c in db.scalars(m.scoped(db, m.Customer))
        }
        verified_value = 0.0
        partial_orders = 0
        missing_qty = 0
        unmatched = 0
        conflicts = 0
        incomplete_pricing = 0
        prod_counts: Counter[str] = Counter()
        cust_counts: Counter[str] = Counter()
        source_counts: Counter[str] = Counter()
        attention_orders: list[dict] = []
        exports_total = int(
            db.scalar(m.scoped(db, m.Export).with_only_columns(func.count(m.Export.id))) or 0
        )

        for o in orders:
            source_counts[o.source_type or "text"] += 1
            if o.customer_id and o.customer_id in cust_names:
                cust_counts[cust_names[o.customer_id]] += 1
            val, complete = _order_value(o)
            if o.status == "Approved":
                verified_value += val
                if not complete:
                    partial_orders += 1
            o_issues: list[str] = []
            for line in o.lines:
                p = line.get("product")
                if p and p.get("name"):
                    prod_counts[p["name"]] += 1
                if o.status == "Pending":
                    if line.get("quantity") is None:
                        missing_qty += 1
                        if "Confirm quantity" not in o_issues:
                            o_issues.append("Confirm quantity")
                    if not line.get("product_id"):
                        unmatched += 1
                        if "Check product" not in o_issues:
                            o_issues.append("Check product")
                    if line.get("status") == "Conflicting Specification":
                        conflicts += 1
                        if "Spec conflict" not in o_issues:
                            o_issues.append("Spec conflict")
                    if line.get("product_id") and _line_amount(line) is None:
                        incomplete_pricing += 1
                        if "Missing price" not in o_issues:
                            o_issues.append("Missing price")
            if o.status == "Pending" and len(attention_orders) < 8:
                attention_orders.append(
                    {
                        "id": o.id,
                        "customer": cust_names.get(o.customer_id, "Walk-in") if o.customer_id else "Walk-in",
                        "source": o.source_type or "text",
                        "created": o.created,
                        "issue": o_issues[0] if o_issues else "Ready to approve",
                        "value": val if complete and val > 0 else None,
                    }
                )

        return {
            "verified_value": round(verified_value, 2),
            "partial_value_orders": partial_orders,
            "exports_total": exports_total,
            "attention_orders": attention_orders,
            "needs_attention": {
                "missing_qty": missing_qty,
                "unmatched": unmatched,
                "conflicts": conflicts,
                "incomplete_pricing": incomplete_pricing,
            },
            "top_products": [
                {"name": k, "count": v} for k, v in prod_counts.most_common(5)
            ],
            "top_customers": [
                {"name": k, "count": v} for k, v in cust_counts.most_common(5)
            ],
            "by_source": dict(source_counts),
        }

    @app.get("/catalogue/health")
    def catalogue_health(db: m.DB):
        total = int(
            db.scalar(m.scoped(db, m.Product).with_only_columns(func.count(m.Product.id)))
            or 0
        )
        missing_price = int(
            db.scalar(
                m.scoped(db, m.Product)
                .with_only_columns(func.count(m.Product.id))
                .where(m.Product.price.is_(None))
            )
            or 0
        )
        missing_unit = int(
            db.scalar(
                m.scoped(db, m.Product)
                .with_only_columns(func.count(m.Product.id))
                .where((m.Product.unit.is_(None)) | (m.Product.unit == ""))
            )
            or 0
        )
        missing_brand = int(
            db.scalar(
                m.scoped(db, m.Product)
                .with_only_columns(func.count(m.Product.id))
                .where((m.Product.brand.is_(None)) | (m.Product.brand == ""))
            )
            or 0
        )
        return {
            "total_products": total,
            "missing_prices": missing_price,
            "missing_units": missing_unit,
            "missing_brands": missing_brand,
        }

    @app.get("/customers/{customer_id}")
    def customer_profile(customer_id: int, db: m.DB):
        c = m.record(db, m.Customer, customer_id)
        orders = list(
            db.scalars(
                m.scoped(db, m.Order)
                .where(m.Order.customer_id == c.id)
                .order_by(m.Order.id.desc())
                .limit(50)
            )
        )
        freq: Counter[str] = Counter()
        last_prices: dict[str, dict] = {}
        approved_total = 0.0
        approved_count = 0
        for o in orders:
            if o.status == "Approved":
                val, _ = _order_value(o)
                approved_total += val
                approved_count += 1
            for line in o.lines:
                p = line.get("product")
                if p and p.get("sku"):
                    freq[p["name"]] += 1
                    if o.status == "Approved" and p["sku"] not in last_prices:
                        last_prices[p["sku"]] = {
                            "sku": p["sku"],
                            "name": p["name"],
                            "price": p.get("price"),
                            "unit": p.get("unit"),
                            "date": o.created,
                        }
        aliases = list(
            db.scalars(
                m.scoped(db, m.CustomerAlias)
                .where(
                    m.CustomerAlias.customer_id == c.id,
                    m.CustomerAlias.active.is_(True),
                )
                .order_by(m.CustomerAlias.id.desc())
            )
        )
        return {
            "id": c.id,
            "name": c.name,
            "contact_person": c.contact_person,
            "phone": c.phone,
            "email": c.email,
            "address": c.address,
            "notes": c.notes,
            "order_count": len(orders),
            "approved_value": round(approved_total, 2),
            "avg_order_value": round(approved_total / approved_count, 2)
            if approved_count
            else None,
            "last_order_date": orders[0].created if orders else None,
            "frequent_products": [
                {"name": k, "count": v} for k, v in freq.most_common(6)
            ],
            "last_prices": list(last_prices.values())[:10],
            "aliases": [
                {"id": a.id, "alias": a.alias, "product_id": a.product_id}
                for a in aliases
            ],
            "orders": [
                {
                    "id": o.id,
                    "created": o.created,
                    "status": o.status,
                    "items": len(o.lines),
                }
                for o in orders[:20]
            ],
        }

    @app.put("/customers/{customer_id}")
    def update_customer(customer_id: int, data: CustomerUpdate, db: m.DB):
        c = m.record(db, m.Customer, customer_id)
        for k, v in data.model_dump().items():
            setattr(c, k, v)
        m.audit(db, "customer.update", c.id)
        db.commit()
        return {"id": c.id, "name": c.name}

    @app.post("/orders/check-duplicate")
    def check_duplicate(data: DuplicateCheck, db: m.DB):
        recent = list(
            db.scalars(
                m.scoped(db, m.Order).order_by(m.Order.id.desc()).limit(40)
            )
        )
        cust = (
            db.scalar(scoped_cust := m.scoped(db, m.Customer).where(m.Customer.name == data.customer))
            if data.customer
            else None
        )
        _ = scoped_cust if data.customer else None
        norm_in = " ".join(data.raw.casefold().split())
        matches = []
        for o in recent:
            norm_old = " ".join(o.raw.casefold().split())
            sim = token_sort_ratio(norm_in, norm_old)
            same_cust = cust is not None and o.customer_id == cust.id
            if sim >= 85 or (same_cust and sim >= 70):
                matches.append(
                    {
                        "id": o.id,
                        "created": o.created,
                        "status": o.status,
                        "similarity": round(sim, 1),
                        "same_customer": same_cust,
                        "raw": o.raw[:160],
                    }
                )
        return {"duplicates": matches[:3]}

    @app.post("/orders/{key}/repeat")
    def repeat_order(key: int, db: m.DB):
        orig = m.record(db, m.Order, key)
        new_lines = [
            {
                "source": line["source"],
                "product_id": line.get("product_id"),
                "quantity": line.get("quantity"),
                "unit": line.get("unit"),
                "original": line.get("original", line["source"]),
                "status": "Manual Match" if line.get("product_id") else "Product Not Found",
                "reason": "Repeat Order",
                "revision": 0,
            }
            for line in orig.lines
        ]
        copy = m.Order(
            business_id=db.info["bid"],
            customer_id=orig.customer_id,
            parent_order_id=orig.id,
            source_type="repeat",
            raw=orig.raw,
            lines=new_lines,
        )
        db.add(copy)
        db.flush()
        m.audit(db, "order.repeat", f"{orig.id}->{copy.id}")
        db.commit()
        return {"id": copy.id}

    @app.post("/orders/{key}/revise")
    def revise_order(key: int, data: RevisionRequest, db: m.DB):
        orig = m.record(db, m.Order, key)
        new_raw = (data.raw or "").strip()
        if new_raw:
            parsed_lines = m.parse(new_raw, db, customer_id=orig.customer_id)
        else:
            parsed_lines = [
                {
                    "source": line["source"],
                    "product_id": line.get("product_id"),
                    "quantity": line.get("quantity"),
                    "unit": line.get("unit"),
                    "original": line.get("original", line["source"]),
                    "status": line.get("status", "Manual Match"),
                    "reason": "Revision",
                    "revision": 0,
                }
                for line in orig.lines
            ]
        rev = m.Order(
            business_id=db.info["bid"],
            customer_id=orig.customer_id,
            parent_order_id=orig.id,
            source_type="revision",
            raw=new_raw or orig.raw,
            lines=parsed_lines,
        )
        db.add(rev)
        db.flush()
        m.audit(db, "order.revise", f"{orig.id}->{rev.id}")
        db.commit()
        orig_map = {line["source"]: line.get("quantity") for line in orig.lines}
        new_map = {line["source"]: line.get("quantity") for line in parsed_lines}
        diff = {
            "added": [k for k in new_map if k not in orig_map],
            "removed": [k for k in orig_map if k not in new_map],
            "changed": [
                {"source": k, "from": orig_map[k], "to": new_map[k]}
                for k in new_map
                if k in orig_map and orig_map[k] != new_map[k]
            ],
        }
        return {"id": rev.id, "parent_order_id": orig.id, "diff": diff}

    @app.post("/orders/{key}/clarification")
    def clarify_order(key: int, data: ClarificationRequest, db: m.DB):
        o = m.record(db, m.Order, key)
        c = m.record(db, m.Customer, o.customer_id) if o.customer_id else None
        name = c.name if c else "Sir/Ma'am"
        questions: list[str] = []
        for line in o.lines:
            src = line["source"]
            missing_parts = []
            if line.get("quantity") is None:
                missing_parts.append("quantity" if data.language == "english" else "kitni quantity")
            if not line.get("unit"):
                missing_parts.append("unit (coil/pcs/box)" if data.language == "english" else "unit (coil/pcs/dabbe)")
            if not line.get("product_id"):
                if line.get("status") == "Conflicting Specification":
                    missing_parts.append("exact specification/size" if data.language == "english" else "sahi specification/size")
                else:
                    missing_parts.append("brand / exact model" if data.language == "english" else "brand ya exact model")
            if missing_parts:
                questions.append(f"• {src}: {', '.join(missing_parts)}")
        if not questions:
            return {"message": f"Order OP-{o.id:04} has all required details.", "issues": 0}
        body = "\n".join(questions[:10])
        if data.language == "hindi":
            greeting = f"नमस्ते {name} जी," if data.tone == "friendly" else f"महोदय {name},"
            msg = f"{greeting}\nआपके ऑर्डर (OP-{o.id:04}) को कन्फर्म करने के लिए कृपया नीचे दी गई जानकारी स्पष्ट करें:\n{body}\nधन्यवाद।"
        elif data.language == "english":
            greeting = f"Hi {name}," if data.tone == "friendly" else f"Dear {name},"
            msg = f"{greeting}\nTo confirm your order (OP-{o.id:04}), please clarify:\n{body}\nThank you."
        else:
            greeting = f"Namaste {name} Ji," if data.tone == "friendly" else f"Dear {name},"
            msg = f"{greeting}\nAapke order (OP-{o.id:04}) ko process karne ke liye please yeh details confirm kar dijiye:\n{body}\nDhanyavaad!"
        return {"message": msg, "issues": len(questions)}

    @app.post("/orders/{key}/confirmation-pdf")
    def confirmation_pdf(key: int, db: m.DB):
        o = m.record(db, m.Order, key)
        c = m.record(db, m.Customer, o.customer_id) if o.customer_id else None
        pdf_bytes = build_confirmation_pdf(db.info["business"].name, o, c)
        m.audit(db, "order.confirmation_pdf", key)
        db.commit()
        return Response(
            pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=Confirmation-OP-{key}.pdf"},
        )

    @app.post("/auth/workspaces")
    def resolve_workspaces(credentials: m.Credentials):
        if m.auth == "local":
            return {
                "token": "local",
                "mode": "local",
                "workspaces": [{"id": 1, "name": "Local workspace", "role": "owner"}],
            }
        import httpx

        try:
            r = httpx.post(
                m.supabase + "/auth/v1/token?grant_type=password",
                headers={"apikey": m.os.environ["SUPABASE_PUBLISHABLE_KEY"]},
                json=credentials.model_dump(),
                timeout=10,
            )
            r.raise_for_status()
            body = r.json()
            token = body["access_token"]
            uid = body["user"]["id"]
        except (httpx.HTTPError, KeyError, ValueError):
            raise HTTPException(401, "Invalid email or password") from None

        from sqlalchemy import select
        from sqlalchemy.orm import Session

        with Session(m.engine) as db:
            rows = db.execute(
                select(m.Business.id, m.Business.name, m.Membership.role)
                .join(m.Membership, m.Membership.business_id == m.Business.id)
                .where(m.Membership.subject == uid)
            ).all()
        return {
            "token": token,
            "mode": "supabase",
            "workspaces": [{"id": bid, "name": name, "role": role} for bid, name, role in rows],
        }

    class RegisterInput(m.Input):
        full_name: str = Field(min_length=1, max_length=120)
        email: str = Field(min_length=3, max_length=160)
        password: str = Field(min_length=8, max_length=128)

    @app.post("/auth/register")
    def register_account(data: RegisterInput):
        if m.auth == "local":
            return {
                "mode": "local",
                "token": "local",
                "business_id": 1,
                "email_verification_required": False,
                "message": "Local mode active — continue to workspace setup.",
            }
        import httpx

        try:
            r = httpx.post(
                m.supabase + "/auth/v1/signup",
                headers={"apikey": m.os.environ["SUPABASE_PUBLISHABLE_KEY"]},
                json={
                    "email": data.email,
                    "password": data.password,
                    "data": {"full_name": data.full_name},
                },
                timeout=10,
            )
            r.raise_for_status()
            body = r.json()
        except httpx.HTTPError as exc:
            raise HTTPException(400, f"Could not create account: {exc}") from None

        token = body.get("access_token")
        return {
            "mode": "supabase",
            "token": token,
            "business_id": None,
            "email_verification_required": not bool(token),
            "message": (
                "Check your email to verify your account before signing in."
                if not token
                else "Account created."
            ),
        }
