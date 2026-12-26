"""Pilot: zero-cost, tool-based, tenant-isolated business assistant."""

from __future__ import annotations

import re
from typing import Any, Literal

from fastapi import FastAPI
from pydantic import Field
from sqlalchemy import func

from api import main as m
from api import queries


class PilotQuery(m.Input):
    query: str = Field(min_length=1, max_length=500)
    page: int = Field(default=0, ge=0, le=20)
    order_id: int | None = Field(default=None, ge=1)
    customer_id: int | None = Field(default=None, ge=1)
    language: Literal["english", "hinglish", "hindi"] = "english"
    last_intent: str | None = Field(default=None, max_length=40)


class PublicPilotQuery(m.Input):
    query: str = Field(min_length=1, max_length=400)


def _answer_public_pilot(query: str) -> dict[str, Any]:
    q = " ".join(query.casefold().split())
    if any(w in q for w in ("excel", "csv", "catalogue", "catalog", "import")):
        return {
            "answer": (
                "Yes. You can import your existing Excel (.xlsx) or CSV product catalogue with worksheet selection, "
                "column mapping, duplicate SKU checks, and Catalogue Health alerts."
            ),
            "actions": [{"label": "Try Interactive Demo", "href": "/demo"}],
            "mode": "public_knowledge_base",
        }
    if any(w in q for w in ("hindi", "hinglish", "language", "devanagari")):
        return {
            "answer": (
                "OrderPilot understands informal Hindi and Hinglish order messages—including trade units like coil, "
                "bundle, dabbe, peti, and Devanagari digits—and generates customer clarifications in Hindi, Hinglish, or English."
            ),
            "actions": [{"label": "Watch Order Flow", "href": "/#story"}],
            "mode": "public_knowledge_base",
        }
    if any(w in q for w in ("quotation", "quote", "margin", "pdf", "booklet")):
        return {
            "answer": (
                "Yes. OrderPilot generates smart quotations from enquiries with 4 PDF templates, customer-specific price history, "
                "owner-only profit margins, and 5 branded Product Booklet PDF templates."
            ),
            "actions": [{"label": "Open Local Demo", "href": "/app"}],
            "mode": "public_knowledge_base",
        }
    if any(w in q for w in ("price", "cost", "plan", "pricing", "free", "trial")):
        return {
            "answer": (
                "Proposed plans start with a limited Free Trial (₹0), Starter (₹999/mo), Growth (₹2,499/mo), "
                "and Professional (₹4,999/mo). Billing is not active during the local pilot phase."
            ),
            "actions": [{"label": "View Pricing", "href": "/pricing"}],
            "mode": "public_knowledge_base",
        }
    if any(w in q for w in ("tally", "erp", "export")):
        return {
            "answer": (
                "Approved orders export to standard Excel, TallyPrime-formatted Excel, Tally XML vouchers, "
                "and downloadable Order Confirmation PDFs. Live TallyPrime desktop import is still pending external verification."
            ),
            "actions": [{"label": "Open Local Demo", "href": "/app"}],
            "mode": "public_knowledge_base",
        }
    if any(w in q for w in ("electrical", "wholesaler", "distributor", "who")):
        return {
            "answer": (
                "OrderPilot is purpose-built for Indian electrical wholesalers and distributors—protecting wire gauges (1.5 vs 2.5 sqmm), "
                "ampere ratings (6A vs 16A vs 32A), poles (SP vs DP), and customer-specific nicknames."
            ),
            "actions": [{"label": "Get Started", "href": "/signup"}],
            "mode": "public_knowledge_base",
        }
    return {
        "answer": (
            "OrderPilot converts customer WhatsApp messages, handwritten slips, PDFs, and Excel sheets into verified sales orders, "
            "quotations, and product booklets—with mandatory human approval before finalizing."
        ),
        "actions": [
            {"label": "Try Interactive Demo", "href": "/demo"},
            {"label": "View Pricing", "href": "/pricing"},
        ],
        "mode": "public_knowledge_base",
    }


def _walkthrough_for(topic: str) -> dict[str, Any] | None:
    t = topic.lower()
    if "quotation" in t or "quote" in t:
        return {
            "id": "create_quotation",
            "title": "Create a customer quotation",
            "steps": [
                {"page": 9, "text": "Open Quotations and select a customer or paste their enquiry."},
                {"page": 9, "text": "Confirm matched products, rates, and applicable discounts."},
                {"page": 9, "text": "Preview the PDF template, finalize, and convert to an order when accepted."},
            ],
        }
    if "import" in t or "catalogue" in t or "catalog" in t or "product" in t:
        return {
            "id": "import_catalogue",
            "title": "Import your product catalogue",
            "steps": [
                {"page": 2, "text": "Open Product catalogue and click Import catalogue."},
                {"page": 2, "text": "Download the template or upload your CSV / Excel sheet."},
                {"page": 2, "text": "Verify column mapping, resolve any duplicate SKUs, and confirm."},
            ],
        }
    if "order" in t or "whatsapp" in t or "create" in t:
        return {
            "id": "first_order",
            "title": "Process a customer order",
            "steps": [
                {"page": 1, "text": "Open New order and select or type the customer name."},
                {"page": 1, "text": "Paste the WhatsApp message, Ctrl+V a screenshot, or drop a PDF/Excel file."},
                {"page": 1, "text": "Click Read order to match items against your catalogue and review."},
            ],
        }
    return None


def _answer_pilot(db: m.DB, req: PilotQuery) -> dict[str, Any]:
    q = " ".join(req.query.casefold().split())
    bid = db.info["bid"]
    _ = bid  # scoped() enforces tenant isolation via db.info["bid"]
    dash = queries.dashboard(db)
    pending_count = int(dash["counts"].get("Pending", 0))
    today_count = int(dash["today"])
    failed_jobs = int(dash["jobs"].get("Failed", 0))
    actions: list[dict[str, Any]] = []
    facts: dict[str, Any] = {"pending": pending_count, "today": today_count, "failed_jobs": failed_jobs}

    # 1. Order-context assistance when viewing an order
    if req.order_id and any(w in q for w in ("this order", "review", "missing", "issue", "clarif", "kya", "help", "check")):
        o = m.record(db, m.Order, req.order_id)
        missing_qty = sum(1 for ln in o.lines if ln.get("quantity") is None)
        unmatched = sum(1 for ln in o.lines if not ln.get("product_id"))
        conflicts = sum(1 for ln in o.lines if ln.get("status") == "Conflicting Specification")
        facts.update(missing_qty=missing_qty, unmatched=unmatched, conflicts=conflicts)
        if missing_qty or unmatched or conflicts:
            actions.append({"label": "Draft clarification", "type": "clarify", "order_id": o.id})
            actions.append({"label": "Show unmatched only", "type": "filter_unmatched"})
        return {
            "answer": (
                f"Order OP-{o.id:04} has {len(o.lines)} items: "
                f"{unmatched} need product verification, {missing_qty} are missing quantity, "
                f"and {conflicts} have specification conflicts."
            ),
            "facts": facts,
            "actions": actions,
            "mode": "deterministic",
        }

    # 2. Guided walkthrough requests
    if any(w in q.split() for w in ("how", "kaise", "guide", "walkthrough", "import", "tutorial", "seekh")):
        wt = _walkthrough_for(q) or _walkthrough_for("order")
        assert wt is not None
        actions.append({"label": "Start walkthrough", "type": "walkthrough", "walkthrough": wt})
        actions.append({"label": "Open Product catalogue", "type": "navigate", "page": 2})
        return {
            "answer": f"Here is a 3-step guide to {wt['title'].lower()}. Click Start walkthrough to follow along.",
            "facts": facts,
            "actions": actions,
            "walkthrough": wt,
            "mode": "deterministic",
        }

    # 3. Missing prices / units / catalogue health
    if not any(term in q for term in ("price list", "pricelist", "booklet", "brochure")) and any(w in q for w in ("price", "rate", "unit", "catalogue", "catalog", "health", "bina")):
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
        facts.update(missing_price=missing_price, missing_unit=missing_unit)
        actions.append({"label": "Open Analytics & Health", "type": "navigate", "page": 7})
        actions.append({"label": "Open Product catalogue", "type": "navigate", "page": 2})
        return {
            "answer": f"In your catalogue, {missing_price} products are missing prices and {missing_unit} are missing units.",
            "facts": facts,
            "actions": actions,
            "mode": "deterministic",
        }

    # 4. Failed orders / processing status
    if any(w in q for w in ("fail", "error", "stuck", "job")):
        actions.append({"label": "Open Needs Review", "type": "navigate", "page": 3, "filter": "Pending"})
        return {
            "answer": f"There are {failed_jobs} failed background jobs and {dash['jobs'].get('Queued', 0)} jobs waiting.",
            "facts": facts,
            "actions": actions,
            "mode": "deterministic",
        }

    # 4b. Price list & Booklet Studio actionable builder
    if any(w in q for w in ("price list", "pricelist", "booklet", "brochure", "without price", "bina price")):
        total_prods = int(
            db.scalar(m.scoped(db, m.Product).with_only_columns(func.count(m.Product.id))) or 0
        )
        brand_rows = [
            b for b in db.scalars(m.scoped(db, m.Product).with_only_columns(m.Product.brand).distinct()) if b
        ]
        matched_brand = next((b for b in sorted(brand_rows, key=len, reverse=True) if f" {b.casefold()} " in f" {q} "), None)
        if matched_brand:
            brand_cnt = int(
                db.scalar(
                    m.scoped(db, m.Product)
                    .with_only_columns(func.count(m.Product.id))
                    .where(m.Product.brand == matched_brand)
                )
                or 0
            )
            facts.update(brand=matched_brand, product_count=brand_cnt)
            actions.append({"label": f"Open Booklets ({matched_brand})", "type": "navigate", "page": 10, "brand": matched_brand})
            return {
                "answer": f"I found {brand_cnt} {matched_brand} products in your catalogue. Open Booklets to generate a price list or price-free catalogue.",
                "facts": facts,
                "actions": actions,
                "mode": "deterministic",
            }
        facts.update(product_count=total_prods)
        actions.append({"label": "Open Booklets", "type": "navigate", "page": 10})
        return {
            "answer": f"Your catalogue has {total_prods} products. Open Booklets to include all products, filter by brand, or export a price-free catalogue.",
            "facts": facts,
            "actions": actions,
            "mode": "deterministic",
        }

    # 4c. Quotations & margin shortcuts
    if any(w in q for w in ("quotation", "quote", "margin", "profit")):
        actions.append({"label": "Open Quotations", "type": "navigate", "page": 9})
        actions.append({"label": "Open Booklets", "type": "navigate", "page": 10})
        return {
            "answer": "You can create quotations from enquiries, check private margins (owner-only), convert accepted quotes to orders, or generate branded PDF booklets.",
            "facts": facts,
            "actions": actions,
            "mode": "deterministic",
        }

    # 5. Customer last order lookup (e.g. "Gupta Ji ka last order")
    cust_rows = list(db.scalars(m.scoped(db, m.Customer).limit(100)))
    matched_cust = next(
        (c for c in cust_rows if c.name.casefold() in q or any(tok in q for tok in c.name.casefold().split() if len(tok) >= 4)),
        None,
    )
    if matched_cust:
        if req.last_intent == "pending_orders" or "pending" in q:
            cust_pending = list(
                db.scalars(
                    m.scoped(db, m.Order)
                    .where(m.Order.customer_id == matched_cust.id, m.Order.status == "Pending")
                    .order_by(m.Order.id.desc())
                    .limit(10)
                )
            )
            if cust_pending:
                actions.append(
                    {"label": f"Open OP-{cust_pending[0].id:04}", "type": "open_order", "order_id": cust_pending[0].id}
                )
            return {
                "answer": f"{matched_cust.name} has {len(cust_pending)} pending order(s) waiting for review.",
                "facts": {"customer": matched_cust.name, "pending": len(cust_pending)},
                "actions": actions,
                "intent": "pending_orders",
                "mode": "deterministic",
            }
        last_o = db.scalar(
            m.scoped(db, m.Order)
            .where(m.Order.customer_id == matched_cust.id)
            .order_by(m.Order.id.desc())
            .limit(1)
        )
        if last_o:
            actions.append({"label": f"Open OP-{last_o.id:04}", "type": "open_order", "order_id": last_o.id})
            actions.append({"label": "Open Customers", "type": "navigate", "page": 6})
            return {
                "answer": f"{matched_cust.name}'s latest order is OP-{last_o.id:04} ({last_o.status}, {len(last_o.lines)} items) from {last_o.created[:10]}.",
                "facts": {"order_id": last_o.id, "customer": matched_cust.name},
                "actions": actions,
                "mode": "deterministic",
            }
        return {
            "answer": f"No orders found yet for {matched_cust.name}.",
            "facts": {"customer": matched_cust.name},
            "actions": [{"label": "Create new order", "type": "navigate", "page": 1}],
            "mode": "deterministic",
        }

    # 6. Pending orders / today's orders / general briefing
    if re.search(r"\b(pending|review|aaj|today|kitne|brief|summary|status)\b", q):
        oldest = db.scalar(
            m.scoped(db, m.Order)
            .where(m.Order.status == "Pending")
            .order_by(m.Order.id.asc())
            .limit(1)
        )
        actions.append({"label": "Review pending orders", "type": "navigate", "page": 3, "filter": "Pending"})
        if oldest:
            actions.append({"label": f"Open oldest (OP-{oldest.id:04})", "type": "open_order", "order_id": oldest.id})
        return {
            "answer": f"You have {pending_count} orders waiting for review and {today_count} orders received today. {dash['unmatched']} items need product verification.",
            "facts": facts,
            "actions": actions,
            "intent": "pending_orders",
            "mode": "deterministic",
        }

    # Fallback: helpful overview + deterministic actions
    actions.append({"label": "Review pending orders", "type": "navigate", "page": 3, "filter": "Pending"})
    actions.append({"label": "Create new order", "type": "navigate", "page": 1})
    return {
        "answer": (
            f"Workspace summary: {pending_count} orders need review, {today_count} received today. "
            "Ask me about pending orders, missing prices, a customer's last order, or how to import your catalogue."
        ),
        "facts": facts,
        "actions": actions,
        "mode": "deterministic",
    }


def register(app: FastAPI) -> None:
    @app.post("/pilot/public")
    def pilot_public(data: PublicPilotQuery):
        return _answer_public_pilot(data.query)

    @app.post("/pilot/ask")
    def pilot_ask(data: PilotQuery, db: m.DB):
        return _answer_pilot(db, data)
