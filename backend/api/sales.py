"""Phase 5C/5D/5E APIs: Business Profile, Price Lists, Quotations, Revisions, Margin, Conversion, and Booklet Studio."""

from __future__ import annotations

import io
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Annotated, Any, Literal

from fastapi import FastAPI, HTTPException, Query, Response
from openpyxl import Workbook
from pydantic import Field, StringConstraints
from sqlalchemy import (
    JSON,
    Boolean,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
    func,
    select,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column as col

from api import finance, pdf_studio
from api import main as m


class BusinessProfile(m.Base):
    __tablename__ = "business_profiles"
    business_id: Mapped[int] = col(ForeignKey("businesses.id"), primary_key=True)
    legal_name: Mapped[str] = col(String(200))
    trading_name: Mapped[str | None] = col(String(200), default=None)
    business_type: Mapped[str | None] = col(String(100), default=None)
    industry: Mapped[str] = col(String(100), default="Electrical Wholesale", server_default="Electrical Wholesale")
    gstin: Mapped[str | None] = col(String(30), default=None)
    pan: Mapped[str | None] = col(String(20), default=None)
    email: Mapped[str | None] = col(String(200), default=None)
    phone: Mapped[str | None] = col(String(60), default=None)
    whatsapp: Mapped[str | None] = col(String(60), default=None)
    website: Mapped[str | None] = col(String(200), default=None)
    address: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    banking: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    branding: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    doc_prefs: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    updated: Mapped[str] = col(default=m.now)


class DocumentSequence(m.Base):
    __tablename__ = "document_sequences"
    business_id: Mapped[int] = col(ForeignKey("businesses.id"), primary_key=True)
    kind: Mapped[str] = col(String(20), primary_key=True)
    year: Mapped[int] = col(primary_key=True)
    next_num: Mapped[int] = col(default=1, server_default="1")


class PriceList(m.Owned, m.Base):
    __tablename__ = "price_lists"
    id: Mapped[int] = col(primary_key=True)
    name: Mapped[str] = col(String(120))
    kind: Mapped[str] = col(String(40), default="dealer", server_default="dealer")
    customer_id: Mapped[int | None] = col(default=None)
    discount_pct: Mapped[float] = col(Numeric(6, 2, asdecimal=False), default=0, server_default="0")
    min_margin_pct: Mapped[float | None] = col(Numeric(6, 2, asdecimal=False), default=None)
    rules: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    active: Mapped[bool] = col(default=True, server_default="1")
    created: Mapped[str] = col(default=m.now)
    __table_args__ = (
        UniqueConstraint("business_id", "name"),
        {"sqlite_autoincrement": True},
    )


class Quotation(m.Owned, m.Base):
    __tablename__ = "quotations"
    id: Mapped[int] = col(primary_key=True)
    number: Mapped[str] = col(String(40))
    revision_no: Mapped[int] = col(default=0, server_default="0")
    parent_quotation_id: Mapped[int | None] = col(default=None)
    customer_id: Mapped[int | None] = col(default=None)
    status: Mapped[str] = col(String(30), default="Draft", server_default="Draft")
    subject: Mapped[str | None] = col(String(200), default=None)
    enquiry_ref: Mapped[str | None] = col(String(120), default=None)
    valid_until: Mapped[str | None] = col(String(30), default=None)
    currency: Mapped[str] = col(String(10), default="INR", server_default="INR")
    tax_inclusive: Mapped[bool] = col(default=False, server_default="0")
    charges: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    lines: Mapped[list[dict[str, Any]]] = col(JSON, default=list, server_default="[]")
    totals: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    business_snapshot: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    customer_snapshot: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    notes: Mapped[str | None] = col(String(2000), default=None)
    terms: Mapped[str | None] = col(String(4000), default=None)
    converted_order_id: Mapped[int | None] = col(default=None)
    history: Mapped[list[dict[str, Any]]] = col(JSON, default=list, server_default="[]")
    version: Mapped[int] = col(default=1, server_default="1")
    created_by: Mapped[str] = col(String(200))
    created: Mapped[str] = col(default=m.now)
    updated: Mapped[str] = col(default=m.now)
    __table_args__ = (
        UniqueConstraint("business_id", "number"),
        {"sqlite_autoincrement": True},
    )


class CatalogueBooklet(m.Owned, m.Base):
    __tablename__ = "catalogue_booklets"
    id: Mapped[int] = col(primary_key=True)
    title: Mapped[str] = col(String(200))
    subtitle: Mapped[str | None] = col(String(300), default=None)
    doc_type: Mapped[str] = col(String(60), default="catalogue", server_default="catalogue")
    template: Mapped[str] = col(String(40), default="wholesale", server_default="wholesale")
    show_prices: Mapped[bool] = col(Boolean, default=True, server_default="1")
    customer_id: Mapped[int | None] = col(default=None)
    price_list_id: Mapped[int | None] = col(default=None)
    product_ids: Mapped[list[int]] = col(JSON, default=list, server_default="[]")
    options: Mapped[dict[str, Any]] = col(JSON, default=dict, server_default="{}")
    created: Mapped[str] = col(default=m.now)
    __table_args__ = {"sqlite_autoincrement": True}  # noqa: RUF012


# --- Pydantic Schemas ---

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class ProfilePayload(m.Input):
    legal_name: ShortText
    trading_name: str | None = Field(default=None, max_length=200)
    business_type: str | None = Field(default=None, max_length=100)
    industry: str = Field(default="Electrical Wholesale", max_length=100)
    gstin: str | None = Field(default=None, max_length=30)
    pan: str | None = Field(default=None, max_length=20)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=60)
    whatsapp: str | None = Field(default=None, max_length=60)
    website: str | None = Field(default=None, max_length=200)
    address: dict[str, Any] = Field(default_factory=dict)
    banking: dict[str, Any] = Field(default_factory=dict)
    branding: dict[str, Any] = Field(default_factory=dict)
    doc_prefs: dict[str, Any] = Field(default_factory=dict)


class PriceListPayload(m.Input):
    name: ShortText
    kind: Literal["dealer", "distributor", "retail", "customer", "promotional"] = "dealer"
    customer_id: int | None = None
    discount_pct: float = Field(default=0.0, ge=0, le=90)
    min_margin_pct: float | None = Field(default=None, ge=0, le=90)
    rules: dict[str, Any] = Field(default_factory=dict)
    active: bool = True


class QuotationLinePayload(m.Input):
    kind: Literal["item", "heading"] = "item"
    product_id: int | None = None
    sku: str | None = Field(default=None, max_length=100)
    name: ShortText
    brand: str | None = Field(default=None, max_length=100)
    unit: str | None = Field(default=None, max_length=40)
    quantity: float | None = Field(default=None, ge=0, le=1e9)
    unit_price: float | None = Field(default=None, ge=0, le=1e9)
    discount_pct: float = Field(default=0, ge=0, le=100)
    discount_fixed: float = Field(default=0, ge=0, le=1e9)
    tax_rate: float = Field(default=0, ge=0, le=28)
    optional: bool = False
    notes: str | None = Field(default=None, max_length=500)


class QuotationPayload(m.Input):
    customer_id: int | None = None
    customer_name: str | None = Field(default=None, max_length=200)
    subject: str | None = Field(default=None, max_length=200)
    enquiry_ref: str | None = Field(default=None, max_length=120)
    valid_until: str | None = Field(default=None, max_length=30)
    tax_inclusive: bool = False
    doc_discount_pct: float = Field(default=0, ge=0, le=100)
    doc_discount_fixed: float = Field(default=0, ge=0, le=1e9)
    freight: float = Field(default=0, ge=0, le=1e9)
    packing: float = Field(default=0, ge=0, le=1e9)
    insurance: float = Field(default=0, ge=0, le=1e9)
    other_charges: float = Field(default=0, ge=0, le=1e9)
    lines: list[QuotationLinePayload] = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    terms: str | None = Field(default=None, max_length=4000)
    version: int | None = None


class EnquiryQuotationPayload(m.Input):
    customer_name: str | None = Field(default=None, max_length=200)
    raw: str = Field(min_length=1, max_length=12000)
    subject: str | None = Field(default=None, max_length=200)


class BookletPayload(m.Input):
    title: ShortText
    subtitle: str | None = Field(default=None, max_length=300)
    doc_type: str = Field(default="catalogue", max_length=60)
    template: Literal[
        "editorial",
        "wholesale",
        "compact_price",
        "visual_grid",
        "promotional",
        "executive_minimal",
        "modern_corporate",
        "visual_catalogue",
        "wholesale_price",
        "premium_editorial",
        "ink_saving",
    ] = "wholesale"
    show_prices: bool = True
    customer_id: int | None = None
    price_list_id: int | None = None
    selection_mode: Literal["ALL_PRODUCTS", "SELECTED_PRODUCTS", "SELECTED_BRANDS"] | None = None
    brands: list[str] = Field(default_factory=list, max_length=200)
    product_ids: list[int] = Field(default_factory=list, max_length=5000)
    options: dict[str, Any] = Field(default_factory=dict)


def _mask_banking(banking: dict[str, Any], role: str) -> dict[str, Any]:
    if role == "owner":
        return banking
    masked = {}
    for k, v in banking.items():
        s = str(v or "")
        masked[k] = ("****" + s[-4:]) if len(s) > 4 else "****"
    return masked


def _biz_snapshot(db: m.DB) -> dict[str, Any]:
    prof = db.get(BusinessProfile, db.info["bid"])
    if not prof:
        return {"name": db.info["business"].name, "legal_name": db.info["business"].name}
    return {
        "name": db.info["business"].name,
        "legal_name": prof.legal_name,
        "trading_name": prof.trading_name,
        "gstin": prof.gstin,
        "phone": prof.phone,
        "email": prof.email,
        "address": prof.address,
        "branding": prof.branding,
    }


def _next_number(db: m.DB, kind: str = "QT") -> str:
    yr = datetime.now(UTC).year
    seq = db.scalar(
        select(DocumentSequence)
        .where(
            DocumentSequence.business_id == db.info["bid"],
            DocumentSequence.kind == kind,
            DocumentSequence.year == yr,
        )
        .with_for_update()
    )
    if not seq:
        seq = DocumentSequence(business_id=db.info["bid"], kind=kind, year=yr, next_num=1)
        db.add(seq)
        db.flush()
    num = seq.next_num
    seq.next_num += 1
    return f"{kind}-{yr}-{num:04d}"


def _serialize_quotation(q: Quotation) -> dict[str, Any]:
    return {
        "id": q.id,
        "number": q.number,
        "revision_no": q.revision_no,
        "parent_quotation_id": q.parent_quotation_id,
        "customer_id": q.customer_id,
        "status": q.status,
        "subject": q.subject,
        "enquiry_ref": q.enquiry_ref,
        "valid_until": q.valid_until,
        "currency": q.currency,
        "tax_inclusive": q.tax_inclusive,
        "charges": q.charges,
        "lines": q.lines,
        "totals": q.totals,
        "business_snapshot": q.business_snapshot,
        "customer_snapshot": q.customer_snapshot,
        "notes": q.notes,
        "terms": q.terms,
        "converted_order_id": q.converted_order_id,
        "history": q.history,
        "version": q.version,
        "created": q.created,
        "updated": q.updated,
    }


def register(app: FastAPI) -> None:
    # --- Business Profile ---
    @app.get("/business-profile")
    def get_profile(db: m.DB):
        prof = db.get(BusinessProfile, db.info["bid"])
        if not prof:
            return {
                "legal_name": db.info["business"].name,
                "industry": "Electrical Wholesale",
                "address": {},
                "banking": {},
                "branding": {"primary_color": "#2563EB"},
                "doc_prefs": {},
            }
        return {
            "legal_name": prof.legal_name,
            "trading_name": prof.trading_name,
            "business_type": prof.business_type,
            "industry": prof.industry,
            "gstin": prof.gstin,
            "pan": prof.pan if db.info["role"] == "owner" else None,
            "email": prof.email,
            "phone": prof.phone,
            "whatsapp": prof.whatsapp,
            "website": prof.website,
            "address": prof.address,
            "banking": _mask_banking(prof.banking or {}, db.info["role"]),
            "branding": prof.branding,
            "doc_prefs": prof.doc_prefs,
            "updated": prof.updated,
        }

    @app.put("/business-profile")
    def save_profile(data: ProfilePayload, db: m.DB):
        m.require(db, "owner")
        prof = db.get(BusinessProfile, db.info["bid"])
        if not prof:
            prof = BusinessProfile(business_id=db.info["bid"], legal_name=data.legal_name)
            db.add(prof)
        for k, v in data.model_dump().items():
            setattr(prof, k, v)
        prof.updated = m.now()
        m.audit(db, "business_profile.update", db.info["bid"])
        db.commit()
        return {"ok": True}

    # --- Price Lists ---
    @app.get("/price-lists")
    def list_price_lists(db: m.DB):
        rows = list(db.scalars(m.scoped(db, PriceList).order_by(PriceList.id.desc())))
        return [
            {
                "id": r.id,
                "name": r.name,
                "kind": r.kind,
                "customer_id": r.customer_id,
                "discount_pct": float(r.discount_pct),
                "min_margin_pct": float(r.min_margin_pct) if r.min_margin_pct is not None else None,
                "rules": r.rules,
                "active": r.active,
            }
            for r in rows
        ]

    @app.post("/price-lists")
    def create_price_list(data: PriceListPayload, db: m.DB):
        m.require(db, "owner")
        if data.customer_id is not None:
            m.record(db, m.Customer, data.customer_id)
        pl = PriceList(business_id=db.info["bid"], **data.model_dump())
        db.add(pl)
        try:
            db.flush()
            m.audit(db, "price_list.create", pl.id)
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "Price list name already exists") from None
        return {"id": pl.id, "name": pl.name}

    @app.get("/price-lists/{key}/excel")
    def export_price_list_excel(key: int, db: m.DB):
        pl = m.record(db, PriceList, key)
        prods = db.scalars(m.scoped(db, m.Product).order_by(m.Product.id).execution_options(yield_per=500))
        wb = Workbook(write_only=True)
        ws = wb.create_sheet()
        assert ws
        ws.title = pl.name[:31]
        ws.append(["SKU", "Product Name", "Brand", "Unit", "Base Price", "List Price"])
        disc = Decimal(str(pl.discount_pct or 0))
        factor = Decimal(1) - (disc / Decimal(100))
        for p in prods:
            base = p.price
            lp = (
                float((Decimal(str(base)) * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
                if base is not None
                else None
            )
            ws.append([p.sku, p.name, p.brand, p.unit, base, lp])
        out = io.BytesIO()
        wb.save(out)
        m.audit(db, "price_list.export", pl.id)
        db.commit()
        return Response(
            out.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=PriceList-{pl.id}.xlsx"},
        )

    # --- Quotations ---
    @app.get("/quotations")
    def list_quotations(
        db: m.DB,
        status: str = "",
        q: str = "",
        min_amount: Annotated[float | None, Query(ge=0)] = None,
    ):
        stmt = m.scoped(db, Quotation)
        if status:
            stmt = stmt.where(Quotation.status == status)
        if q.strip():
            stmt = stmt.where(Quotation.number.icontains(q.strip(), autoescape=True))
        rows = list(db.scalars(stmt.order_by(Quotation.id.desc()).limit(100)))
        out = [_serialize_quotation(r) for r in rows]
        if min_amount is not None:
            out = [r for r in out if (r["totals"].get("grand_total") or 0) >= min_amount]
        return out

    @app.get("/quotations/{key}")
    def get_quotation(key: int, db: m.DB):
        return _serialize_quotation(m.record(db, Quotation, key))

    @app.post("/quotations")
    def create_quotation(data: QuotationPayload, db: m.DB):
        cid = data.customer_id
        cust_snap: dict[str, Any] = {}
        if cid is not None:
            c = m.record(db, m.Customer, cid)
            cust_snap = {"id": c.id, "name": c.name, "phone": c.phone, "address": c.address}
        elif data.customer_name:
            c_obj = db.scalar(m.scoped(db, m.Customer).where(m.Customer.name == data.customer_name))
            if not c_obj:
                c_obj = m.Customer(business_id=db.info["bid"], name=data.customer_name)
                db.add(c_obj)
                db.flush()
            cid = c_obj.id
            cust_snap = {"id": c_obj.id, "name": c_obj.name, "phone": c_obj.phone, "address": c_obj.address}

        try:
            calc = finance.calculate_quotation(
                [ln.model_dump() for ln in data.lines],
                tax_inclusive=data.tax_inclusive,
                doc_discount_pct=data.doc_discount_pct,
                doc_discount_fixed=data.doc_discount_fixed,
                freight=data.freight,
                packing=data.packing,
                insurance=data.insurance,
                other_charges=data.other_charges,
            )
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None

        q = Quotation(
            business_id=db.info["bid"],
            number=_next_number(db, "QT"),
            customer_id=cid,
            status="Draft",
            subject=data.subject,
            enquiry_ref=data.enquiry_ref,
            valid_until=data.valid_until,
            tax_inclusive=data.tax_inclusive,
            charges={
                "doc_discount_pct": data.doc_discount_pct,
                "doc_discount_fixed": data.doc_discount_fixed,
                "freight": data.freight,
                "packing": data.packing,
                "insurance": data.insurance,
                "other_charges": data.other_charges,
            },
            lines=calc["lines"],
            totals=calc["totals"],
            business_snapshot=_biz_snapshot(db),
            customer_snapshot=cust_snap,
            notes=data.notes,
            terms=data.terms,
            history=[{"at": m.now(), "actor": db.info["actor"], "event": "Created draft"}],
            created_by=db.info["actor"],
        )
        db.add(q)
        db.flush()
        m.audit(db, "quotation.create", q.number)
        db.commit()
        return _serialize_quotation(q)

    @app.post("/quotations/from-enquiry")
    def quotation_from_enquiry(data: EnquiryQuotationPayload, db: m.DB):
        cid = None
        cust_snap: dict[str, Any] = {}
        if data.customer_name:
            c_obj = db.scalar(m.scoped(db, m.Customer).where(m.Customer.name == data.customer_name))
            if not c_obj:
                c_obj = m.Customer(business_id=db.info["bid"], name=data.customer_name)
                db.add(c_obj)
                db.flush()
            cid = c_obj.id
            cust_snap = {"id": c_obj.id, "name": c_obj.name}
        parsed = m.parse(data.raw, db, customer_id=cid)
        pids = {ln["product_id"] for ln in parsed if ln.get("product_id")}
        prod_map = {
            p.id: p for p in db.scalars(m.scoped(db, m.Product).where(m.Product.id.in_(pids)))
        }
        q_lines: list[dict[str, Any]] = []
        for ln in parsed:
            p = prod_map.get(ln.get("product_id"))
            q_lines.append(
                {
                    "kind": "item",
                    "product_id": p.id if p else None,
                    "sku": p.sku if p else None,
                    "name": (p.name if p else ln["source"])[:200],
                    "brand": p.brand if p else None,
                    "unit": ln.get("unit"),
                    "quantity": ln.get("quantity"),
                    "unit_price": p.price if p else None,
                    "discount_pct": 0,
                    "discount_fixed": 0,
                    "tax_rate": 0,
                    "optional": False,
                }
            )
        calc = finance.calculate_quotation(q_lines)
        q = Quotation(
            business_id=db.info["bid"],
            number=_next_number(db, "QT"),
            customer_id=cid,
            status="Draft",
            subject=data.subject or "Quotation against customer enquiry",
            lines=calc["lines"],
            totals=calc["totals"],
            business_snapshot=_biz_snapshot(db),
            customer_snapshot=cust_snap,
            history=[{"at": m.now(), "actor": db.info["actor"], "event": "Extracted from enquiry"}],
            created_by=db.info["actor"],
        )
        db.add(q)
        db.flush()
        m.audit(db, "quotation.from_enquiry", q.number)
        db.commit()
        return _serialize_quotation(q)

    @app.put("/quotations/{key}")
    def update_quotation(key: int, data: QuotationPayload, db: m.DB):
        q = m.record(db, Quotation, key)
        if q.status != "Draft":
            raise HTTPException(409, "Only Draft quotations can be edited directly; create a revision.")
        if data.version is not None and data.version != q.version:
            raise HTTPException(409, "Quotation changed concurrently. Reload first.")
        fields = data.model_fields_set
        existing_charges = q.charges or {}
        tax_inc = data.tax_inclusive if "tax_inclusive" in fields else bool(q.tax_inclusive)
        d_pct = data.doc_discount_pct if "doc_discount_pct" in fields else float(existing_charges.get("doc_discount_pct", 0))
        d_fix = data.doc_discount_fixed if "doc_discount_fixed" in fields else float(existing_charges.get("doc_discount_fixed", 0))
        ch_freight = data.freight if "freight" in fields else float(existing_charges.get("freight", 0))
        ch_packing = data.packing if "packing" in fields else float(existing_charges.get("packing", 0))
        ch_ins = data.insurance if "insurance" in fields else float(existing_charges.get("insurance", 0))
        ch_other = data.other_charges if "other_charges" in fields else float(existing_charges.get("other_charges", 0))
        calc = finance.calculate_quotation(
            [ln.model_dump() for ln in data.lines],
            tax_inclusive=tax_inc,
            doc_discount_pct=d_pct,
            doc_discount_fixed=d_fix,
            freight=ch_freight,
            packing=ch_packing,
            insurance=ch_ins,
            other_charges=ch_other,
        )
        if "subject" in fields:
            q.subject = data.subject
        if "enquiry_ref" in fields:
            q.enquiry_ref = data.enquiry_ref
        if "valid_until" in fields:
            q.valid_until = data.valid_until
        q.tax_inclusive = tax_inc
        q.charges = {
            "doc_discount_pct": d_pct,
            "doc_discount_fixed": d_fix,
            "freight": ch_freight,
            "packing": ch_packing,
            "insurance": ch_ins,
            "other_charges": ch_other,
        }
        q.lines = calc["lines"]
        q.totals = calc["totals"]
        if "notes" in fields:
            q.notes = data.notes
        if "terms" in fields:
            q.terms = data.terms
        q.version += 1
        q.updated = m.now()
        m.audit(db, "quotation.update", q.number)
        db.commit()
        return _serialize_quotation(q)

    @app.post("/quotations/{key}/status")
    def transition_quotation(
        key: int,
        db: m.DB,
        status: Literal[
            "Finalized", "Sent", "Revision Requested", "Accepted", "Rejected", "Expired", "Cancelled"
        ],
    ):
        m.require(db, "owner", "operator")
        q = m.record(db, Quotation, key)
        allowed: dict[str, set[str]] = {
            "Draft": {"Finalized", "Cancelled"},
            "Finalized": {"Sent", "Accepted", "Revision Requested", "Rejected", "Expired", "Cancelled"},
            "Sent": {"Accepted", "Revision Requested", "Rejected", "Expired", "Cancelled"},
            "Revision Requested": {"Finalized", "Cancelled"},
        }
        if status not in allowed.get(q.status, set()):
            raise HTTPException(
                409,
                f"Cannot move quotation from {q.status} to {status}. Finalize draft before sending or accepting.",
            )
        if status == "Finalized":
            if not q.lines or not any(ln.get("kind") != "heading" for ln in q.lines):
                raise HTTPException(422, "Add at least one item before finalizing")
            if q.status == "Draft":
                q.business_snapshot = _biz_snapshot(db)
        q.status = status
        q.updated = m.now()
        q.history = [*q.history, {"at": m.now(), "actor": db.info["actor"], "event": f"Status -> {status}"}]
        m.audit(db, f"quotation.{status.lower().replace(' ', '_')}", q.number)
        db.commit()
        return _serialize_quotation(q)

    @app.post("/quotations/{key}/revise")
    def revise_quotation(key: int, db: m.DB):
        orig = m.record(db, Quotation, key)
        base_num = orig.number.split("-R")[0]
        existing_revs = list(
            db.scalars(
                m.scoped(db, Quotation).where(Quotation.number.startswith(base_num))
            )
        )
        next_rev = max((r.revision_no for r in existing_revs), default=0) + 1
        rev = Quotation(
            business_id=db.info["bid"],
            number=f"{base_num}-R{next_rev}",
            revision_no=next_rev,
            parent_quotation_id=orig.id,
            customer_id=orig.customer_id,
            status="Draft",
            subject=orig.subject,
            enquiry_ref=orig.enquiry_ref,
            valid_until=orig.valid_until,
            tax_inclusive=orig.tax_inclusive,
            charges=orig.charges,
            lines=orig.lines,
            totals=orig.totals,
            business_snapshot=_biz_snapshot(db),
            customer_snapshot=orig.customer_snapshot,
            notes=orig.notes,
            terms=orig.terms,
            history=[{"at": m.now(), "actor": db.info["actor"], "event": f"Revision from {orig.number}"}],
            created_by=db.info["actor"],
        )
        db.add(rev)
        db.flush()
        m.audit(db, "quotation.revise", f"{orig.number}->{rev.number}")
        db.commit()
        return _serialize_quotation(rev)

    @app.post("/quotations/{key}/convert")
    def convert_quotation_to_order(key: int, db: m.DB):
        m.require(db, "owner", "operator")
        q = db.scalar(
            m.scoped(db, Quotation).where(Quotation.id == key).with_for_update()
        )
        if not q:
            raise HTTPException(404, "Record no longer exists")
        if q.converted_order_id is not None or q.status == "Converted to Order":
            raise HTTPException(409, "Quotation has already been converted to an order")
        if q.status not in ("Accepted", "Finalized", "Sent"):
            raise HTTPException(409, "Finalize or mark quotation Accepted before converting to an order")
        order_lines = []
        for ln in q.lines:
            if ln.get("kind") == "heading" or ln.get("optional"):
                continue
            order_lines.append(
                {
                    "source": ln["name"],
                    "product_id": ln.get("product_id"),
                    "quantity": ln.get("quantity"),
                    "unit": ln.get("unit"),
                    "unit_price": ln.get("unit_price"),
                    "discount_pct": ln.get("discount_pct", 0),
                    "discount_fixed": ln.get("discount_fixed", 0),
                    "tax_rate": ln.get("tax_rate", 0),
                    "line_total": ln.get("line_total"),
                    "quotation_id": q.id,
                    "quotation_number": q.number,
                    "charges": q.charges,
                    "original": f"{ln['name']} ({q.number})",
                    "status": "Manual Match" if ln.get("product_id") else "Product Not Found",
                    "reason": f"Quotation {q.number}",
                    "revision": 0,
                }
            )
        if not order_lines:
            raise HTTPException(422, "Quotation has no convertible item lines")
        order = m.Order(
            business_id=db.info["bid"],
            customer_id=q.customer_id,
            source_type="quotation",
            raw=f"Converted from {q.number} | Terms: {q.terms or 'Standard'}",
            lines=order_lines,
        )
        db.add(order)
        db.flush()
        q.converted_order_id = order.id
        q.status = "Converted to Order"
        q.updated = m.now()
        q.history = [*q.history, {"at": m.now(), "actor": db.info["actor"], "event": f"Converted -> OP-{order.id:04}"}]
        m.audit(db, "quotation.convert", f"{q.number}->OP-{order.id:04}")
        db.commit()
        return {"quotation_id": q.id, "order_id": order.id, "status": q.status}

    @app.get("/quotations/{key}/margin")
    def quotation_margin(
        key: int,
        db: m.DB,
        target_margin: Annotated[float, Query(ge=0, lt=100)] = 15.0,
    ):
        m.require(db, "owner")
        q = m.record(db, Quotation, key)
        pids = {ln["product_id"] for ln in q.lines if ln.get("product_id")}
        prods = db.scalars(m.scoped(db, m.Product).where(m.Product.id.in_(pids)))
        costs: dict[int, float | None] = {}
        for p in prods:
            raw_cost = (p.details or {}).get("purchase")
            try:
                costs[p.id] = float(raw_cost) if raw_cost is not None else None
            except (TypeError, ValueError):
                costs[p.id] = None
        ch = q.charges or {}
        return finance.calculate_margin(
            q.lines,
            costs,
            target_margin_pct=target_margin,
            doc_discount_pct=ch.get("doc_discount_pct", 0),
            doc_discount_fixed=ch.get("doc_discount_fixed", 0),
        )

    @app.post("/quotations/{key}/pdf")
    def quotation_pdf(
        key: int,
        db: m.DB,
        template: Literal["executive", "modern", "compact_trade", "showcase"] = "executive",
    ):
        q = m.record(db, Quotation, key)
        pdf_bytes = pdf_studio.render_quotation_pdf(_serialize_quotation(q), template=template)
        m.audit(db, "quotation.pdf", f"{q.number}:{template}")
        db.commit()
        return Response(
            pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={q.number}-{template}.pdf"},
        )

    # --- Booklet Studio ---
    def _resolve_booklet_products(
        db: m.DB,
        selection_mode: str,
        product_ids: list[int],
        brands: list[str],
        price_list_id: int | None,
    ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        stmt = m.scoped(db, m.Product)
        if selection_mode == "SELECTED_PRODUCTS":
            if not product_ids:
                raise HTTPException(422, "Choose products first")
            stmt = stmt.where(m.Product.id.in_(product_ids))
        elif selection_mode == "SELECTED_BRANDS":
            if not brands:
                raise HTTPException(422, "Choose brands first")
            stmt = stmt.where(m.Product.brand.in_(brands))
        elif selection_mode != "ALL_PRODUCTS" or product_ids or brands:
            raise HTTPException(422, "Selection does not match the requested mode")
        prods = db.scalars(stmt.order_by(m.Product.id).execution_options(yield_per=500))
        disc = Decimal(0)
        if price_list_id is not None:
            pl = m.record(db, PriceList, price_list_id)
            disc = Decimal(str(pl.discount_pct or 0))
        factor = Decimal(1) - (disc / Decimal(100))
        prod_dicts: list[dict[str, Any]] = []
        missing_price = 0
        for p in prods:
            if p.price is None:
                missing_price += 1
                lp = None
            else:
                lp = float(
                    (Decimal(str(p.price)) * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                )
            prod_dicts.append(
                {
                    "id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "brand": p.brand,
                    "unit": p.unit,
                    "price": p.price,
                    "list_price": lp,
                }
            )
        eligible_count = len(prod_dicts)
        if selection_mode == "SELECTED_PRODUCTS" and eligible_count != len(set(product_ids)):
            raise HTTPException(404, "One or more selected products are unavailable")
        if selection_mode == "SELECTED_BRANDS" and set(brands) != {p["brand"] for p in prod_dicts}:
            raise HTTPException(404, "One or more selected brands are unavailable")
        summary = {
            "eligible_count": eligible_count,
            "included_count": len(prod_dicts),
            "excluded_count": max(0, eligible_count - len(prod_dicts)),
            "missing_price_count": missing_price,
            "truncated": eligible_count > len(prod_dicts),
            "discount_pct": float(disc),
        }
        return prod_dicts, summary

    @app.get("/booklets")
    def list_booklets(db: m.DB):
        rows = list(db.scalars(m.scoped(db, CatalogueBooklet).order_by(CatalogueBooklet.id.desc()).limit(50)))
        total_catalog = int(
            db.scalar(m.scoped(db, m.Product).with_only_columns(func.count(m.Product.id))) or 0
        )
        out = []
        for b in rows:
            opts = b.options or {}
            mode = opts.get("selection_mode") or ("SELECTED_PRODUCTS" if b.product_ids else "ALL_PRODUCTS")
            count = opts.get("resolved_count")
            if opts.get("status") != "FINALISED":
                if mode == "ALL_PRODUCTS":
                    count = total_catalog
                else:
                    condition = (m.Product.brand.in_(opts.get("brands") or []) if mode == "SELECTED_BRANDS"
                                 else m.Product.id.in_(b.product_ids or []))
                    count = db.scalar(m.scoped(db, m.Product).where(condition).with_only_columns(func.count(m.Product.id)))
            if count is None:
                count = len(b.product_ids) if b.product_ids else total_catalog
            out.append(
                {
                    "id": b.id,
                    "title": b.title,
                    "subtitle": b.subtitle,
                    "doc_type": b.doc_type,
                    "template": b.template,
                    "show_prices": b.show_prices,
                    "status": opts.get("status", "DRAFT"),
                    "selection_mode": mode,
                    "product_count": int(count),
                    "created": b.created,
                }
            )
        return out

    @app.post("/booklets")
    def create_booklet(data: BookletPayload, db: m.DB):
        if data.customer_id is not None:
            m.record(db, m.Customer, data.customer_id)
        mode = data.selection_mode or ("SELECTED_PRODUCTS" if data.product_ids else "ALL_PRODUCTS")
        _prods, summary = _resolve_booklet_products(
            db, mode, data.product_ids, data.brands, data.price_list_id
        )
        opts = {
            "settings": data.options,
            "selection_mode": mode,
            "brands": data.brands,
            "status": "DRAFT",
            "resolved_count": summary["included_count"],
        }
        payload = data.model_dump(exclude={"selection_mode", "brands", "options"})
        b = CatalogueBooklet(business_id=db.info["bid"], **payload, options=opts)
        db.add(b)
        db.flush()
        m.audit(db, "booklet.create", b.id)
        db.commit()
        return {
            "id": b.id,
            "title": b.title,
            "status": "DRAFT",
            "selection_mode": mode,
            "product_count": summary["included_count"],
            **summary,
        }

    @app.get("/booklets/{key}/summary")
    def booklet_summary(key: int, db: m.DB):
        b = m.record(db, CatalogueBooklet, key)
        opts = b.options or {}
        if opts.get("status") == "FINALISED" and opts.get("snapshot"):
            snap = opts["snapshot"]
            return {
                "id": b.id,
                "status": "FINALISED",
                "eligible_count": snap.get("resolved_count", len(snap.get("products", []))),
                "included_count": len(snap.get("products", [])),
                "excluded_count": 0,
                "missing_price_count": sum(1 for p in snap.get("products", []) if p.get("price") is None),
                "truncated": False,
            }
        mode = opts.get("selection_mode") or ("SELECTED_PRODUCTS" if b.product_ids else "ALL_PRODUCTS")
        _, summary = _resolve_booklet_products(
            db, mode, list(b.product_ids or []), list(opts.get("brands") or []), b.price_list_id
        )
        return {"id": b.id, "status": opts.get("status", "DRAFT"), **summary}

    def _booklet_customer(db: m.DB, b: CatalogueBooklet) -> dict[str, Any]:
        if b.customer_id is None:
            return {}
        customer = m.record(db, m.Customer, b.customer_id)
        return {"name": customer.name, "address": customer.address, "phone": customer.phone}

    @app.post("/booklets/{key}/finalise")
    def finalise_booklet(key: int, db: m.DB):
        b = m.record(db, CatalogueBooklet, key)
        opts = dict(b.options or {})
        if opts.get("status") == "FINALISED":
            return {"id": b.id, "status": "FINALISED"}
        mode = opts.get("selection_mode") or ("SELECTED_PRODUCTS" if b.product_ids else "ALL_PRODUCTS")
        _prods, summary = _resolve_booklet_products(
            db, mode, list(b.product_ids or []), list(opts.get("brands") or []), b.price_list_id
        )
        if not _prods:
            raise HTTPException(422, "Add products before finalising")
        opts["status"] = "FINALISED"
        opts["resolved_count"] = summary["included_count"]
        opts["snapshot"] = {
            "business_snapshot": _biz_snapshot(db),
            "products": _prods,
            "customer_snapshot": _booklet_customer(db, b),
            "discount_pct": summary["discount_pct"],
            "resolved_count": summary["included_count"],
            "finalised_at": m.now(),
        }
        b.options = opts
        m.audit(db, "booklet.finalise", b.id)
        db.commit()
        return {"id": b.id, "status": "FINALISED", "product_count": summary["included_count"]}

    @app.post("/booklets/{key}/revise")
    def revise_booklet(key: int, db: m.DB):
        orig = m.record(db, CatalogueBooklet, key)
        orig_opts = orig.options or {}
        rev_no = int(orig_opts.get("revision_no", 0)) + 1
        new_opts = {
            "selection_mode": orig_opts.get("selection_mode") or ("SELECTED_PRODUCTS" if orig.product_ids else "ALL_PRODUCTS"),
            "brands": list(orig_opts.get("brands") or []),
            "status": "DRAFT",
            "revision_no": rev_no,
            "parent_booklet_id": orig.id,
        }
        copy_b = CatalogueBooklet(
            business_id=db.info["bid"],
            title=f"{orig.title} (Rev {rev_no})",
            subtitle=orig.subtitle,
            doc_type=orig.doc_type,
            template=orig.template,
            show_prices=orig.show_prices,
            customer_id=orig.customer_id,
            price_list_id=orig.price_list_id,
            product_ids=list(orig.product_ids or []),
            options=new_opts,
        )
        db.add(copy_b)
        db.flush()
        m.audit(db, "booklet.revise", f"{orig.id}->{copy_b.id}")
        db.commit()
        return {"id": copy_b.id, "title": copy_b.title, "status": "DRAFT"}

    @app.post("/booklets/{key}/pdf")
    def booklet_pdf(
        key: int,
        db: m.DB,
    ):
        b = m.record(db, CatalogueBooklet, key)
        opts = b.options or {}
        if opts.get("status") == "FINALISED" and opts.get("snapshot"):
            snap = opts["snapshot"]
            prod_dicts = snap["products"]
            biz_snap = snap["business_snapshot"]
            customer_snap = snap.get("customer_snapshot", {})
        else:
            mode = opts.get("selection_mode") or ("SELECTED_PRODUCTS" if b.product_ids else "ALL_PRODUCTS")
            prod_dicts, _ = _resolve_booklet_products(
                db,
                mode,
                list(b.product_ids or []),
                list(opts.get("brands") or []),
                b.price_list_id,
            )
            biz_snap = _biz_snapshot(db)
            customer_snap = _booklet_customer(db, b)
        pdf_bytes = pdf_studio.render_booklet_pdf(
            {"title": b.title, "subtitle": b.subtitle, "template": b.template, "show_prices": b.show_prices,
             "customer_snapshot": customer_snap},
            prod_dicts,
            biz_snap,
        )
        m.audit(db, "booklet.pdf", b.id)
        db.commit()
        safe_biz = "".join(c if c.isascii() and c.isalnum() else "_" for c in pdf_studio._safe_biz_name(biz_snap))[:60]
        return Response(
            pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={safe_biz}_Booklet_{b.id}_{b.template}.pdf"},
        )
