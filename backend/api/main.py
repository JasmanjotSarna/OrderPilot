import asyncio
import hashlib
import io
import json
import os
import re
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from openpyxl import Workbook
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import (
    JSON,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    create_engine,
    delete,
    event,
    func,
    or_,
    select,
    text,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session
from sqlalchemy.orm import mapped_column as col

from api import adapters, ai_providers, electrical, extraction, schema_v2

root = Path(__file__).resolve().parents[1]
load_dotenv(root / ".env")
demo = os.getenv("ORDERPILOT_DEMO") == "1"


def now() -> str:
    return datetime.now(UTC).isoformat()


class Base(DeclarativeBase):
    pass


class Business(Base):
    __tablename__ = "businesses"
    id: Mapped[int] = col(primary_key=True)
    name: Mapped[str]
    ai_enabled: Mapped[bool] = col(default=False)


class Membership(Base):
    __tablename__ = "memberships"
    business_id: Mapped[int] = col(ForeignKey("businesses.id"), primary_key=True)
    subject: Mapped[str] = col(primary_key=True)
    role: Mapped[str]


class Owned:
    business_id: Mapped[int] = col(ForeignKey("businesses.id"), index=True)


class Audit(Owned, Base):
    __tablename__ = "audit"
    id: Mapped[int] = col(primary_key=True)
    actor: Mapped[str]
    action: Mapped[str]
    target: Mapped[str]
    created: Mapped[str] = col(default=now)


class Usage(Owned, Base):
    __tablename__ = "usage"
    id: Mapped[int] = col(primary_key=True)
    provider: Mapped[str]
    reserved: Mapped[int]
    created: Mapped[str] = col(default=now)
    outcome: Mapped[str] = col(default="reserved")
    tokens: Mapped[int | None]


class Attachment(Owned, Base):
    __tablename__ = "attachments"
    id: Mapped[str] = col(primary_key=True)
    order_id: Mapped[int]
    mime: Mapped[str]
    created: Mapped[str] = col(default=now)
    __table_args__ = (
        ForeignKeyConstraint(
            ["business_id", "order_id"], ["orders.business_id", "orders.id"]
        ),
    )


class Product(Owned, Base):
    __tablename__ = "products"
    id: Mapped[int] = col(primary_key=True)
    sku: Mapped[str] = col(String(200))
    details: Mapped[dict] = col(JSON, default=dict, server_default="{}")
    barcode: Mapped[str | None] = col(String(200))
    version: Mapped[int] = col(default=1, server_default="1")
    name: Mapped[str]
    brand: Mapped[str | None]
    unit: Mapped[str | None]
    price: Mapped[float | None] = col(Numeric(12, 2, asdecimal=False))
    aliases: Mapped[list[str]] = col(JSON)
    demo: Mapped[bool] = col(default=demo)
    __table_args__ = {"sqlite_autoincrement": True}  # noqa: RUF012


Index("uq_sku", Product.business_id, func.lower(Product.sku), unique=True)


Index("uq_barcode", Product.business_id, Product.barcode, unique=True)
Index("catalogue_page", Product.business_id, Product.id)
Index("ix_products_brand", Product.business_id, Product.brand)


class CustomerAlias(Owned, Base):
    __tablename__ = "customer_aliases"
    id: Mapped[int] = col(primary_key=True)
    customer_id: Mapped[int]
    product_id: Mapped[int] = col(ForeignKey("products.id", ondelete="CASCADE"))
    alias: Mapped[str] = col(String(200))
    norm_alias: Mapped[str] = col(String(200))
    spec_alias: Mapped[str] = col(String(200))
    active: Mapped[bool] = col(default=True, server_default="1")
    created_by: Mapped[str]
    created: Mapped[str] = col(default=now)
    __table_args__ = (
        ForeignKeyConstraint(
            ["business_id", "customer_id"],
            ["customers.business_id", "customers.id"],
            ondelete="CASCADE",
        ),
        {"sqlite_autoincrement": True},
    )


Index(
    "ix_customer_aliases_lookup",
    CustomerAlias.business_id,
    CustomerAlias.customer_id,
    CustomerAlias.norm_alias,
    CustomerAlias.active,
)
Index(
    "ix_customer_aliases_spec",
    CustomerAlias.business_id,
    CustomerAlias.customer_id,
    CustomerAlias.spec_alias,
    CustomerAlias.active,
)
Index("ix_customer_aliases_product", CustomerAlias.business_id, CustomerAlias.product_id)


class ImportLog(Owned, Base):
    __tablename__ = "imports"
    id: Mapped[str] = col(primary_key=True)
    created: Mapped[str] = col(default=now)
    report: Mapped[dict] = col(JSON)


Index("import_history", ImportLog.business_id, ImportLog.created)


class Customer(Owned, Base):
    __tablename__ = "customers"
    id: Mapped[int] = col(primary_key=True)
    name: Mapped[str]
    contact_person: Mapped[str | None] = col(String(200), default=None)
    phone: Mapped[str | None] = col(String(60), default=None)
    email: Mapped[str | None] = col(String(200), default=None)
    address: Mapped[str | None] = col(String(500), default=None)
    notes: Mapped[str | None] = col(String(1000), default=None)
    __table_args__ = (
        UniqueConstraint("business_id", "name"),
        UniqueConstraint("business_id", "id"),
    )
    demo: Mapped[bool] = col(default=demo)


class Order(Owned, Base):
    __tablename__ = "orders"
    id: Mapped[int] = col(primary_key=True)
    customer_id: Mapped[int | None]
    parent_order_id: Mapped[int | None] = col(default=None)
    source_type: Mapped[str] = col(String(40), default="text", server_default="text")
    __table_args__ = (
        UniqueConstraint("business_id", "id"),
        ForeignKeyConstraint(
            ["business_id", "customer_id"], ["customers.business_id", "customers.id"]
        ),
    )
    raw: Mapped[str]
    created: Mapped[str] = col(default=now)
    status: Mapped[str] = col(default="Pending")
    lines: Mapped[list[dict]] = col(JSON)
    demo: Mapped[bool] = col(default=demo)


Index("order_timeline", Order.business_id, Order.created, Order.id)


class Export(Owned, Base):
    __tablename__ = "exports"
    id: Mapped[int] = col(primary_key=True)
    order_id: Mapped[int]
    __table_args__ = (
        ForeignKeyConstraint(
            ["business_id", "order_id"], ["orders.business_id", "orders.id"]
        ),
    )
    created: Mapped[str] = col(default=now)


Job, Term, Receipt, Lane, Dispatch, Capacity = schema_v2.models(Base)
for table, cols in schema_v2.indexes.items():
    t = Base.metadata.tables[table]
    Index("ix_scope_" + table, t.c.business_id, *(t.c[c] for c in cols))


def tenant(db: Session, bid: int):
    db.info["bid"] = bid
    if db.get_bind().dialect.name == "postgresql":
        db.execute(
            text("SELECT set_config('pilot.tenant',:bid,true)"), {"bid": str(bid)}
        )


def provision(db: Session, name: str, ai_enabled=False):
    if db.get_bind().dialect.name == "postgresql":
        bid = db.scalar(
            text("SELECT nextval(pg_get_serial_sequence('businesses','id'))")
        )
        tenant(db, bid)
        obj = Business(id=bid, name=name, ai_enabled=ai_enabled)
    else:
        obj = Business(name=name, ai_enabled=ai_enabled)
    db.add(obj)
    db.flush()
    db.add(Lane(id=obj.id))
    return obj


stage = os.getenv("APP_ENV", "local")
hosted = stage != "local" or bool(os.getenv("RENDER"))
auth = os.getenv("AUTH_PROVIDER", "local")
storage = os.getenv("STORAGE_PROVIDER", "local")
folder = Path(os.getenv("DATA_DIR", root / "data"))
url = (
    os.getenv("DATABASE_URL", "")
    .replace("postgres://", "postgresql+psycopg://", 1)
    .replace("postgresql://", "postgresql+psycopg://", 1)
)
origins = os.getenv(
    "FRONTEND_ORIGIN", "http://localhost:3000,http://127.0.0.1:3000"
).split(",")
hosts = os.getenv(
    "API_HOST", os.getenv("RENDER_EXTERNAL_HOSTNAME", "localhost,127.0.0.1,testserver")
).split(",")
supabase = os.getenv("SUPABASE_URL", "").rstrip("/")
if auth not in ("supabase", "local") or storage not in ("supabase", "local"):
    raise RuntimeError("Invalid adapter")
if hosted and (
    demo
    or auth != "supabase"
    or storage != "supabase"
    or not url.startswith("postgresql+psycopg://")
    or not all(o.startswith("https://") for o in origins)
    or len(hosts) != 1
    or "*" in hosts[0]
):
    raise RuntimeError(
        "Hosted mode requires Postgres, Supabase and explicit HTTPS origin and host"
    )
if "supabase" in (auth, storage) and not supabase.startswith("https://"):
    raise RuntimeError("Configure HTTPS SUPABASE_URL")
if auth == "supabase" and not os.getenv("SUPABASE_PUBLISHABLE_KEY"):
    raise RuntimeError("Missing auth key")
if storage == "supabase" and not os.getenv("SUPABASE_SERVICE_ROLE_KEY"):
    raise RuntimeError("Missing storage key")
if demo and (url or auth != "local" or storage != "local"):
    raise RuntimeError("Demo requires isolated local adapters")
if not url:
    folder.mkdir(parents=True, exist_ok=True)
    url = "sqlite:///" + str(folder / ("demo.db" if demo else "orders.db"))
engine = create_engine(
    url,
    pool_pre_ping=True,
    pool_size=int(os.getenv("DB_POOL_SIZE", "12")),
    max_overflow=int(os.getenv("DB_OVERFLOW", "8")),
    pool_timeout=15,
    **({"connect_args": {"timeout": 20}} if url.startswith("sqlite") else {}),
)


if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def sqlite_settings(connection, record):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA secure_delete=ON")


def identity(request: Request):
    if auth == "local":
        if request.headers.get("x-business-id", "1") != "1":
            raise HTTPException(403, "Local workspace only")
        return "local", 1
    bearer = request.headers.get("authorization", "")
    if not bearer.startswith("Bearer "):
        raise HTTPException(401, "Sign in required")
    try:
        business = int(request.headers.get("x-business-id", ""))
        if not 0 < business < 2**31:
            raise ValueError()
        r = httpx.get(
            supabase + "/auth/v1/user",
            headers={
                "apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"],
                "Authorization": bearer,
            },
            timeout=8,
        )
        r.raise_for_status()
        user = r.json()
        if not user["id"] or user.get("is_anonymous"):
            raise ValueError()
        return user["id"], business
    except (ValueError, KeyError, httpx.HTTPError):
        raise HTTPException(401, "Invalid session or business") from None


def database(request: Request, principal: Annotated[tuple, Depends(identity)]):
    subject, bid = principal
    with Session(engine, expire_on_commit=False) as db:
        if engine.dialect.name == "sqlite" and request.method != "GET":
            db.execute(text("BEGIN IMMEDIATE"))
        tenant(db, bid)
        stmt = (
            select(Business, Membership)
            .join(Membership, Membership.business_id == Business.id)
            .where(Business.id == bid, Membership.subject == subject)
        )
        if request.method != "GET":
            stmt = stmt.with_for_update(of=Business)
        business, member = db.execute(stmt).first() or (None, None)
        if (
            not business
            or not member
            or member.role not in ("owner", "operator", "viewer")
        ):
            raise HTTPException(403, "Membership required")
        db.info.update(bid=bid, actor=subject, role=member.role, business=business)
        if request.method != "GET":
            require(db, "operator", "owner")
        yield db


def require(db: Session, *roles: str):
    if db.info["role"] not in roles:
        raise HTTPException(403, "Role not permitted")


def scoped(db: Session, model):
    return select(model).where(model.business_id == db.info["bid"])


def audit(db: Session, action: str, target):
    db.add(
        Audit(
            business_id=db.info["bid"],
            actor=db.info["actor"],
            action=action,
            target=str(target),
        )
    )


DB = Annotated[Session, Depends(database, scope="function")]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.admission = asyncio.Semaphore(
        min(24, int(os.getenv("DB_POOL_SIZE", "12")))
    )
    init()
    yield


app = FastAPI(lifespan=lifespan)


@app.exception_handler(RequestValidationError)
async def safe_validation(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422, content={"detail": [{"msg": e["msg"]} for e in exc.errors()]}
    )


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method in ("POST", "PUT", "DELETE") and request.headers.get(
        "origin"
    ) not in [None, *origins]:
        return Response(status_code=403)
    if request.url.path == "/imports" and request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or int(length) > 7500000:
            return JSONResponse(
                status_code=413, content={"detail": "Use a smaller file (max 5 MiB)"}
            )
    if request.url.path == "/health":
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response
    timeout = float(os.getenv("ADMISSION_TIMEOUT", "5"))
    try:
        await asyncio.wait_for(app.state.admission.acquire(), timeout=timeout)
    except TimeoutError:
        return JSONResponse(
            status_code=503,
            content={"detail": "Server busy, please retry"},
            headers={"Retry-After": "1"},
        )
    try:
        response = await call_next(request)
    finally:
        app.state.admission.release()
    response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(
    CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"]
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)


def init():
    from alembic import command
    from alembic.config import Config

    config = Config(str(root / "alembic.ini"))

    if engine.dialect.name == "postgresql":
        with engine.connect() as conn:
            if conn.scalar(
                text(
                    "SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            ):
                raise RuntimeError("Runtime must not bypass PostgreSQL RLS")
    with engine.begin() as connection:
        if engine.dialect.name == "postgresql":
            connection.execute(text("SELECT pg_advisory_xact_lock(70988230)"))
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    if auth == "local":
        with Session(engine) as db:
            tenant(db, 1)
            if not db.get(Business, 1):
                db.add(Business(id=1, name="Local workspace"))
                db.add(Lane(id=1))
                db.flush()
                db.add(Membership(business_id=1, subject="local", role="owner"))
                db.commit()


@app.get("/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"ok": True}


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
Price = Annotated[float, Field(ge=0, lt=1e10, multiple_of=0.01)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Item(Input):
    version: int | None = None
    barcode: Name | None = None
    sku: Name
    name: Name
    brand: Name | None = None
    unit: Name | None = None
    price: Price | None = None
    aliases: list[Name] = Field(default_factory=list, max_length=100)


class Entry(Input):
    customer: Name | None = None
    raw: str = Field(min_length=1, max_length=12000)


class Line(Input):
    source: Name
    expected: dict | None = None
    product_id: int | None
    quantity: float | None = Field(gt=0, le=1e9, allow_inf_nan=False)
    unit: Name | None


class Review(Input):
    lines: list[Line] = Field(min_length=1, max_length=200)
    status: Literal["Pending", "Approved", "Rejected"]
    revision: int


def record(db: Session, model, key):
    obj = db.scalar(scoped(db, model).where(model.id == key))
    if not obj:
        raise HTTPException(404, "Record no longer exists")
    return obj


def snapshot(p: Product) -> dict:
    return Item.model_validate(p, from_attributes=True).model_dump() | {
        "id": p.id,
        "details": {k: v for k, v in (p.details or {}).items() if k != "purchase"},
    }


@app.get("/state")
def state(db: DB):
    customers = {c.id: c.name for c in db.scalars(scoped(db, Customer))}
    exports: dict[int, list[str]] = {}
    for e in db.scalars(scoped(db, Export)):
        exports.setdefault(e.order_id, []).append(e.created)
    return {
        "demo": demo,
        "role": db.info["role"],
        "provider": provider if db.info["business"].ai_enabled else "off",
        "business": db.info["business"].name,
        "direct": storage == "supabase",
        "products": [
            snapshot(p)
            for p in db.scalars(scoped(db, Product).order_by(Product.id).limit(50))
        ],
        "orders": [
            {
                "id": o.id,
                "customer": customers.get(o.customer_id) if o.customer_id else None,
                "raw": o.raw,
                "created": o.created,
                "status": o.status,
                "lines": o.lines,
                "exports": exports.get(o.id, []),
            }
            for o in db.scalars(scoped(db, Order).order_by(Order.id.desc()))
        ],
    }


@app.get("/products")
def browse(
    db: DB,
    q: str = "",
    brand: str = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    ids: str = "",
    size: Annotated[int, Query(ge=1, le=100)] = 25,
    sort: Literal["id", "name", "sku"] = "id",
):
    stmt = scoped(db, Product)
    if ids:
        keys = [int(k) for k in ids.split(",") if k.isdecimal() and len(k) <= 10]
        stmt = stmt.where(Product.id.in_(keys[:400]))
    if q:
        term_hits = (
            scoped(db, Term)
            .with_only_columns(Term.product_id)
            .where(Term.term.icontains(q, autoescape=True))
        )
        stmt = stmt.where(
            or_(
                Product.name.icontains(q, autoescape=True),
                Product.sku.icontains(q, autoescape=True),
                Product.brand.icontains(q, autoescape=True),
                Product.barcode.icontains(q, autoescape=True),
                Product.id.in_(term_hits),
            )
        )
    if brand:
        stmt = stmt.where(Product.brand == brand)
    rows = list(
        db.scalars(
            stmt.order_by(getattr(Product, sort), Product.id)
            .offset(offset)
            .limit(400 if ids else size + 1)
        )
    )
    return {
        "items": [snapshot(p) for p in (rows if ids else rows[:size])],
        "more": len(rows) > size,
        "brands": []
        if ids or offset > 0
        else list(
            db.scalars(
                scoped(db, Product)
                .with_only_columns(Product.brand)
                .where(Product.brand.is_not(None))
                .distinct()
                .limit(200)
            )
        ),
    }


def index_product(db: Session, p: Product):
    reindex_batch(db, [p])


def reindex_batch(db: Session, products: list[Product]):
    if not products:
        return
    bid = products[0].business_id
    db.execute(
        delete(Term).where(
            Term.business_id == bid, Term.product_id.in_([p.id for p in products])
        )
    )
    rows: list[dict] = []
    for p in products:
        terms = {norm(x) for x in [p.sku, p.name, p.barcode, *p.aliases] if x}
        terms.update("@" + electrical.normalize(x) for x in [p.name, *p.aliases])
        rows.extend({"business_id": bid, "product_id": p.id, "term": t} for t in terms)
    for i in range(0, len(rows), 500):
        db.execute(Term.__table__.insert(), rows[i : i + 500])


def candidates(db: Session, source: str):
    normalized = electrical.normalize(source)
    ids = (
        scoped(db, Term)
        .with_only_columns(Term.product_id)
        .where(Term.term.in_([norm(source), "@" + normalized]))
    )
    exact = list(db.scalars(scoped(db, Product).where(Product.id.in_(ids)).limit(101)))
    if exact:
        return exact if len(exact) <= 100 else []
    words = sorted(set(normalized.split()), key=lambda w: (-len(w), w))[:3]
    if not words:
        return []
    stmt = scoped(db, Product).where(
        or_(*(Product.name.icontains(w[:5], autoescape=True) for w in words))
    )
    return list(db.scalars(stmt.order_by(Product.id).limit(64)))


def check_aliases(db, p, aliases):
    for alias in aliases:
        if electrical.conflicts(alias, p):
            raise HTTPException(422, "Alias conflicts with product specifications")
        others = scoped(db, Term).where(
            Term.product_id != p.id,
            Term.term.in_([norm(alias), "@" + electrical.normalize(alias)]),
        )
        if db.scalar(others.limit(1)):
            raise HTTPException(
                409, "Alias already belongs to another product. Edit its aliases first."
            )


class AliasInput(Input):
    alias: Name
    version: int
    confirmed: Literal[True]


class CustomerAliasInput(Input):
    customer_id: int | None = None
    customer: Name | None = None
    alias: Name
    confirmed: Literal[True]


@app.get("/customers")
def list_customers(db: DB, q: str = "", limit: Annotated[int, Query(ge=1, le=200)] = 50):
    stmt = scoped(db, Customer)
    if q.strip():
        stmt = stmt.where(Customer.name.icontains(q.strip(), autoescape=True))
    rows = list(db.scalars(stmt.order_by(Customer.name, Customer.id).limit(limit)))
    return [{"id": c.id, "name": c.name} for c in rows]


@app.get("/customers/{customer_id}/aliases")
def list_customer_aliases(customer_id: int, db: DB):
    record(db, Customer, customer_id)
    rows = list(
        db.scalars(
            scoped(db, CustomerAlias)
            .where(CustomerAlias.customer_id == customer_id)
            .order_by(CustomerAlias.active.desc(), CustomerAlias.id.desc())
            .limit(200)
        )
    )
    return [
        {
            "id": a.id,
            "customer_id": a.customer_id,
            "product_id": a.product_id,
            "alias": a.alias,
            "active": a.active,
            "created_by": a.created_by,
            "created": a.created,
        }
        for a in rows
    ]


@app.post("/products/{key}/customer-aliases")
def approve_customer_alias(key: int, data: CustomerAliasInput, db: DB):
    require(db, "owner")
    p = record(db, Product, key)
    if data.customer_id is not None:
        cust = record(db, Customer, data.customer_id)
    elif data.customer:
        cust = db.scalar(scoped(db, Customer).where(Customer.name == data.customer))
        if not cust:
            cust = Customer(business_id=db.info["bid"], name=data.customer)
            db.add(cust)
            db.flush()
    else:
        raise HTTPException(422, "Customer required")
    if electrical.conflicts(data.alias, p):
        raise HTTPException(422, "Alias conflicts with product specifications")
    n_alias = norm(data.alias)
    s_alias = electrical.normalize(data.alias)
    existing = list(
        db.scalars(
            scoped(db, CustomerAlias).where(
                CustomerAlias.customer_id == cust.id,
                CustomerAlias.active.is_(True),
                or_(
                    CustomerAlias.norm_alias == n_alias,
                    CustomerAlias.spec_alias == s_alias,
                ),
            )
        )
    )
    for old in existing:
        if old.product_id == p.id and old.alias == data.alias:
            return {
                "id": old.id,
                "customer_id": cust.id,
                "product_id": p.id,
                "alias": old.alias,
                "active": old.active,
            }
        old.active = False
    entry = CustomerAlias(
        business_id=db.info["bid"],
        customer_id=cust.id,
        product_id=p.id,
        alias=data.alias,
        norm_alias=n_alias,
        spec_alias=s_alias,
        active=True,
        created_by=db.info["actor"],
    )
    db.add(entry)
    db.flush()
    audit(db, "customer_alias.approve", f"{cust.id}:{p.id}:{entry.id}")
    db.commit()
    return {
        "id": entry.id,
        "customer_id": cust.id,
        "product_id": p.id,
        "alias": entry.alias,
        "active": entry.active,
    }


@app.post("/products/{key}/aliases")
def approve_alias(key: int, data: AliasInput, db: DB):
    require(db, "owner")
    p = record(db, Product, key)
    if p.version != data.version:
        raise HTTPException(409, "Product changed. Reload first.")
    check_aliases(db, p, [data.alias])
    if data.alias not in p.aliases:
        if len(p.aliases) >= 100:
            raise HTTPException(422, "Alias limit reached")
        p.aliases = [*p.aliases, data.alias]
        p.version += 1
        index_product(db, p)
        audit(db, "alias.approve", p.id)
        db.commit()
    return snapshot(p)


@app.post("/products")
def save_product(item: Item, db: DB, key: int | None = None):
    require(db, "owner")
    p = record(db, Product, key) if key else Product(business_id=db.info["bid"])
    if key and item.version is None and (hosted or os.getenv("STRICT_VERSION") == "1"):
        raise HTTPException(422, "Product version required")
    if key and item.version is not None and item.version != p.version:
        raise HTTPException(409, "Product changed. Reload the catalogue.")
    if key:
        p.version += 1
    for k, v in item.model_dump(exclude={"version"}).items():
        if key and k == "barcode" and k not in item.model_fields_set:
            continue
        setattr(p, k, v)
    db.add(p)
    try:
        db.flush()
        check_aliases(db, p, p.aliases)
        index_product(db, p)
        audit(db, "product.save", p.id)
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "SKU already exists")
    return p.id


@app.delete("/products/{key}")
def remove(key: int, db: DB):
    require(db, "owner")
    audit(db, "product.delete", key)
    db.delete(record(db, Product, key))
    db.commit()


def norm(s: str) -> str:
    return " ".join(s.casefold().split())


def match(source: str, products: list[Product]):
    info = electrical.explain(source, products)
    return next((p for p in products if p.id == info["product_id"]), None), info[
        "reason"
    ]


def customer_alias_map(
    db: Session, customer_id: int | None, sources: list[str]
) -> tuple[dict[int, list[str]], dict[int, Product]]:
    if not customer_id or not sources:
        return {}, {}
    norms = {norm(s) for s in sources if s}
    specs = {electrical.normalize(s) for s in sources if s}
    rows = list(
        db.scalars(
            scoped(db, CustomerAlias).where(
                CustomerAlias.customer_id == customer_id,
                CustomerAlias.active.is_(True),
                or_(
                    CustomerAlias.norm_alias.in_(norms),
                    CustomerAlias.spec_alias.in_(specs),
                ),
            )
        )
    )
    if not rows:
        return {}, {}
    cmap: dict[int, list[str]] = {}
    pids = set()
    for row in rows:
        cmap.setdefault(row.product_id, []).append(row.alias)
        pids.add(row.product_id)
    prods = {
        p.id: p for p in db.scalars(scoped(db, Product).where(Product.id.in_(pids)))
    }
    return cmap, prods


def parse(
    raw: str, products: list[Product] | Session, customer_id: int | None = None
) -> list[dict]:
    rows = list(electrical.split(raw))
    if not 1 <= len(rows) <= 200:
        raise HTTPException(422, "Enter 1-200 order lines")
    batch: dict[str, dict[int, Product]] = {}
    cmap: dict[int, list[str]] = {}
    cprods: dict[int, Product] = {}
    if isinstance(products, Session):
        cmap, cprods = customer_alias_map(
            products, customer_id, [r["source"] for r in rows]
        )
        if len(rows) > 1:
            terms = {
                v
                for r in rows
                for v in (norm(r["source"]), "@" + electrical.normalize(r["source"]))
            }
            stmt = (
                scoped(products, Product)
                .join(
                    Term,
                    (Term.product_id == Product.id)
                    & (Term.business_id == Product.business_id),
                )
                .where(Term.term.in_(terms))
                .add_columns(Term.term)
            )
            hits = products.execute(stmt.limit(2001)).all()
            # Never rank a partial set as a unique match.
            if len(hits) <= 2000:
                for p, term in hits:
                    batch.setdefault(term, {})[p.id] = p
    for r in rows:
        source = r["source"]
        if isinstance(products, Session):
            exact = batch.get(norm(source), {}) | batch.get(
                "@" + electrical.normalize(source), {}
            )
            pool_map: dict[int, Product] = {}
            if 0 < len(exact) <= 100:
                pool_map.update(exact)
            else:
                for p in candidates(products, source):
                    pool_map[p.id] = p
            pool_map.update(cprods)
            pool = list(pool_map.values())
            bid = products.info["bid"]
        else:
            pool = products
            bid = None
        r.update(electrical.explain(source, pool, bid, customer_aliases=cmap))
    return rows


def reserve(db: Session, kind: str, key: str, payload: str):
    digest = hashlib.sha256(payload.encode()).hexdigest()
    old = db.scalar(scoped(db, Receipt).where(Receipt.kind == kind, Receipt.key == key))
    if old:
        if old.digest != digest:
            raise HTTPException(409, "Key already used with different input")
        return old, True
    timestamp = time.time()
    minute, day = db.execute(
        scoped(db, Receipt)
        .with_only_columns(
            func.count(Receipt.key).filter(Receipt.created >= timestamp - 60),
            func.count(Receipt.key),
        )
        .where(Receipt.kind == kind, Receipt.created >= timestamp - 86400)
    ).one()
    if minute >= int(os.getenv(kind.upper() + "_RPM", "180")) or day >= int(
        os.getenv(kind.upper() + "_DAY", "2000")
    ):
        raise HTTPException(429, "Business quota reached")
    receipt = Receipt(
        business_id=db.info["bid"],
        kind=kind,
        key=key,
        created=timestamp,
        digest=digest,
        target="",
    )
    db.add(receipt)
    return receipt, False


@app.post("/orders")
def create(
    entry: Entry,
    db: DB,
    idempotency_key: Annotated[str | None, Header(max_length=128)] = None,
):
    receipt, old = reserve(
        db, "order", idempotency_key or uuid4().hex, entry.model_dump_json()
    )
    if old:
        return int(receipt.target)
    cid = None
    if entry.customer:
        c = db.scalar(scoped(db, Customer).where(Customer.name == entry.customer))
        if not c:
            c = Customer(business_id=db.info["bid"], name=entry.customer)
            db.add(c)
            db.flush()
        cid = c.id
    lines = parse(entry.raw, db, customer_id=cid)
    order = Order(
        business_id=db.info["bid"], customer_id=cid, raw=entry.raw, lines=lines
    )
    db.add(order)
    db.flush()
    receipt.target = str(order.id)
    audit(db, "order.create", order.id)
    db.commit()
    return order.id


@app.put("/orders/{key}")
def review(key: int, data: Review, db: DB):
    o = record(db, Order, key)
    if o.status != "Pending" or data.revision != o.lines[0]["revision"]:
        raise HTTPException(409, "Order changed. Reload before reviewing.")
    rows = []
    ids = {line.product_id for line in data.lines if line.product_id is not None}
    lookup = {
        p.id: p for p in db.scalars(scoped(db, Product).where(Product.id.in_(ids)))
    }
    if len(lookup) != len(ids):
        raise HTTPException(404, "Product unavailable. Rematch the affected line.")
    previous: dict[str, list[dict]] = {}
    for saved in reversed(o.lines):
        previous.setdefault(saved["source"], []).append(saved)
    for line in data.lines:
        same = previous.get(line.source)
        original = same.pop() if same else {}
        p = lookup.get(line.product_id) if line.product_id is not None else None
        if p and data.status == "Approved":
            bad = electrical.conflicts(line.source, p)
            if bad or (p.details or {}).get("active") is False:
                raise HTTPException(
                    422,
                    "Resolve product conflict before approval: "
                    + ", ".join(bad or ["Inactive product"]),
                )
        if p and line.expected is not None and line.expected != snapshot(p):
            raise HTTPException(409, "Catalogue changed. Reload and review again.")
        if data.status == "Approved" and (not p or not line.quantity or not line.unit):
            raise HTTPException(422, "Resolve product, quantity and unit for every row")
        evidence = {
            "reason": "Manual" if p else "Unmatched",
            "status": "Manual Match" if p else "Product Not Found",
        }
        if original.get("product_id") == line.product_id and original.get("status"):
            evidence.update(
                {
                    k: original[k]
                    for k in (
                        "reason",
                        "status",
                        "attributes",
                        "alternatives",
                        "suggestion",
                    )
                    if k in original
                }
            )
        rows.append(
            line.model_dump(exclude={"expected"})
            | evidence
            | {
                "original": original.get("original", line.source),
                "product": snapshot(p) if p else None,
                "revision": data.revision + 1,
            }
        )
    o.lines = rows
    if data.status != "Pending":
        require(db, "owner")
    audit(db, "order." + data.status, key)
    o.status = data.status
    db.commit()


@app.post("/orders/{key}/excel")
def excel(key: int, db: DB):
    o = record(db, Order, key)
    if o.status != "Approved":
        raise HTTPException(409, "Approval required")
    c = record(db, Customer, o.customer_id) if o.customer_id else None
    book = Workbook()
    sheet = book.active
    assert sheet
    sheet.title = "Sales order"
    mapping = json.loads(os.getenv("EXPORT_HEADERS", "{}"))

    def append(values):
        sheet.append(
            [
                re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", v)
                if isinstance(v, str)
                else v
                for v in values
            ]
        )
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"

    append(
        [
            mapping.get(h, h)
            for h in [
                "Reference",
                "Customer",
                "SKU",
                "Product",
                "Brand",
                "Quantity",
                "Unit",
                "Catalogue price",
                "Catalogue unit",
                "Description",
                "Original order",
                "Created UTC",
            ]
        ]
    )
    for row in o.lines:
        p = row["product"]
        append(
            [
                ("DEMO-" if o.demo else "") + f"OP-{key:04}",
                c.name if c else None,
                p["sku"],
                p["name"],
                p["brand"],
                row["quantity"],
                row["unit"],
                p["price"],
                p["unit"],
                row["source"],
                o.raw,
                o.created,
            ]
        )
    sheet.freeze_panes = "A2"
    out = io.BytesIO()
    book.save(out)
    audit(db, "order.export", key)
    db.add(Export(business_id=db.info["bid"], order_id=key))
    db.commit()
    return Response(
        out.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=OP-{key}.xlsx"},
    )


store = (
    adapters.LocalStore(folder)
    if storage == "local"
    else adapters.SupabaseStore(supabase)
)
provider = os.getenv("AI_PROVIDER", "off")
if provider not in ("off", "ollama", "gemini") or (demo and provider != "off"):
    raise RuntimeError("Invalid AI provider or demo mode")
retention = int(os.getenv("FILE_RETENTION_DAYS", "30"))
if retention < 1:
    raise RuntimeError("Retention must be at least one day")


@app.get("/audit")
def activity(db: DB):
    require(db, "owner")
    return list(db.scalars(scoped(db, Audit).order_by(Audit.id.desc()).limit(200)))


def object_key(file: Attachment):
    return f"{file.business_id}/{file.id}"


@app.post("/orders/{key}/files")
async def upload(key: int, request: Request, db: DB):
    record(db, Order, key)
    if storage == "supabase":
        raise HTTPException(400, "Use direct upload")
    reserve(db, "upload", uuid4().hex, str(key))
    mime, data = await adapters.validate_upload(request)
    return persist(db, key, mime, data, uuid4().hex)


def persist(db, key, mime, data, file_id):
    file = Attachment(id=file_id, business_id=db.info["bid"], order_id=key, mime=mime)
    db.add(file)
    audit(db, "file.upload", file.id)
    db.flush()
    store.apply("POST", object_key(file), data)
    try:
        db.commit()
    except Exception:
        store.apply("DELETE", object_key(file))
        raise
    return file.id


class UploadSpec(Input):
    mime: adapters.FileType
    size: int = Field(gt=0, le=adapters.LIMIT)


@app.post("/orders/{key}/upload")
def authorize(key: int, spec: UploadSpec, db: DB):
    if storage != "supabase":
        raise HTTPException(404)
    record(db, Order, key)
    ticket = uuid4().hex
    receipt, _ = reserve(db, "upload", ticket, str(key))
    receipt.target = json.dumps([key, spec.mime, spec.size])
    signed = store.sign(f"{db.info['bid']}/incoming/{ticket}")
    audit(db, "file.authorize", ticket)
    db.commit()
    return {"ticket": ticket, "url": signed}


@app.post("/uploads/{ticket}/complete")
def complete(ticket: str, db: DB):
    receipt = db.scalar(
        scoped(db, Receipt).where(Receipt.kind == "upload", Receipt.key == ticket)
    )
    if not receipt or not receipt.target:
        raise HTTPException(404, "Upload missing")
    if receipt.created < time.time() - 900:
        raise HTTPException(410, "Upload expired")
    if receipt.target == "done":
        return ticket
    key, mime, size = json.loads(receipt.target)
    record(db, Order, key)
    path = f"{db.info['bid']}/incoming/{ticket}"
    try:
        data = store.apply("GET", path)
        if len(data) != size:
            raise HTTPException(422, "Size mismatch")
        _, clean = adapters.sanitize(mime, data)
        receipt.target = "done"
        return persist(db, key, mime, clean, ticket)
    finally:
        try:
            store.apply("DELETE", path)
        except HTTPException:
            pass  # The retention sweep retries abandoned staging keys.


@app.get("/orders/{key}/files")
def files(key: int, db: DB):
    record(db, Order, key)
    return list(db.scalars(scoped(db, Attachment).where(Attachment.order_id == key)))


@app.get("/files/{key}")
def download(key: str, db: DB):
    file = record(db, Attachment, key)
    if file.created < cutoff():
        raise HTTPException(410, "Expired")
    data = store.apply("GET", object_key(file))
    audit(db, "file.read", key)
    db.commit()
    return Response(
        data,
        media_type=file.mime,
        headers={
            "Content-Disposition": "attachment",
            "X-Content-Type-Options": "nosniff",
        },
    )


def cutoff():
    return (datetime.now(UTC) - timedelta(days=retention)).isoformat()


def erase(db: Session, file: Attachment):
    store.apply("DELETE", object_key(file))
    audit(db, "file.delete", file.id)
    db.delete(file)
    db.commit()


@app.delete("/files/{key}")
def delete_file(key: str, db: DB):
    require(db, "owner")
    erase(db, record(db, Attachment, key))


@app.get("/ai/health")
def ai_health(db: DB):
    return ai_providers.provider_health(db.info["business"].ai_enabled)


@app.post("/orders/extract")
async def create_from_document(
    request: Request,
    db: DB,
    customer: Annotated[str | None, Query(max_length=200)] = None,
    filename: Annotated[str, Query(max_length=200)] = "",
    rotate: Annotated[int, Query(ge=0, le=270)] = 0,
    idempotency_key: Annotated[str | None, Header(max_length=128)] = None,
):
    mime, data = await adapters.validate_upload(request)
    digest_seed = hashlib.sha256(data).hexdigest() + f":{customer or ''}:{rotate}"
    receipt, old = reserve(
        db, "order", idempotency_key or uuid4().hex, digest_seed
    )
    if old:
        return {"id": int(receipt.target), "replayed": True}

    result = extraction.extract_document(
        mime, data, filename=filename, rotate_deg=rotate
    )
    cust_name = (customer or result.order.customer_name or "").strip() or None
    cid = None
    if cust_name:
        c = db.scalar(scoped(db, Customer).where(Customer.name == cust_name))
        if not c:
            c = Customer(business_id=db.info["bid"], name=cust_name)
            db.add(c)
            db.flush()
        cid = c.id

    lines: list[dict] = []
    if result.order.lines:
        cmap, cprods = customer_alias_map(
            db, cid, [line.product_description for line in result.order.lines]
        )
        for line in result.order.lines[:200]:
            desc = line.sku or line.product_description
            pool_map = {p.id: p for p in candidates(db, desc)}
            pool_map.update(cprods)
            explained = electrical.explain(
                desc,
                list(pool_map.values()),
                db.info["bid"],
                customer_aliases=cmap,
            )
            lines.append(
                {
                    "source": desc[:200],
                    "quantity": line.quantity,
                    "unit": line.unit,
                    "original": line.original_line[:200],
                    "revision": 0,
                    "provenance": line.provenance,
                    "source_page": line.source_page,
                    "source_location": line.source_location,
                }
                | explained
            )
    elif result.raw_text.strip():
        lines = parse(result.raw_text[:12000], db, customer_id=cid)
        for row in lines:
            row["provenance"] = "customer_provided"
    else:
        lines = [
            {
                "source": filename or result.source_type,
                "quantity": None,
                "unit": None,
                "original": filename or result.source_type,
                "revision": 0,
                "product_id": None,
                "suggestion": None,
                "status": "Product Not Found",
                "reason": "Unmatched",
                "attributes": {},
                "alternatives": [],
                "provenance": "customer_provided",
            }
        ]

    raw_saved = (result.raw_text or f"[Document: {filename or mime}]")[:12000]
    order = Order(
        business_id=db.info["bid"],
        customer_id=cid,
        raw=raw_saved,
        lines=lines,
    )
    db.add(order)
    db.flush()
    receipt.target = str(order.id)
    file_id = uuid4().hex
    file = Attachment(
        id=file_id, business_id=db.info["bid"], order_id=order.id, mime=mime
    )
    db.add(file)
    audit(db, "order.extract", f"{order.id}:{result.method}")
    db.flush()
    store.apply("POST", object_key(file), data)
    try:
        db.commit()
    except Exception:
        store.apply("DELETE", object_key(file))
        raise
    return {
        "id": order.id,
        "attachment_id": file_id,
        "source_type": result.source_type,
        "method": result.method,
        "warnings": result.quality_warnings,
        "ocr_pages": result.ocr_pages,
    }


@app.get("/ai/usage")
def usage(db: DB):
    require(db, "owner")
    return list(db.scalars(scoped(db, Usage).order_by(Usage.id.desc()).limit(200)))


class Suggestion(Input):
    source: Name
    consent: Literal[True]


@app.post("/ai/suggest", status_code=202)
def suggestion(
    data: Suggestion,
    db: DB,
    idempotency_key: Annotated[str, Header(min_length=1, max_length=128)],
):
    from api.worker import enqueue

    return enqueue(db, data.source, idempotency_key)


@app.get("/jobs/{key}")
def job_status(key: str, db: DB):
    job = record(db, Job, key)
    return {
        "id": key,
        "status": job.status,
        "suggestion": job.result,
        "attempts": job.attempts,
        "tokens": job.tokens,
        "processing_ms": round(job.duration * 1000),
        "wait_ms": round(((job.started or time.time()) - job.created) * 1000),
    }


class Credentials(Input):
    email: Name
    password: str = Field(min_length=1, max_length=512)
    model_config = ConfigDict(str_strip_whitespace=False)


@app.post("/session")
def login(credentials: Credentials):
    if auth != "supabase":
        raise HTTPException(404)
    try:
        r = httpx.post(
            supabase + "/auth/v1/token?grant_type=password",
            headers={"apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"]},
            json=credentials.model_dump(),
            timeout=10,
        )
        r.raise_for_status()
        return {"token": r.json()["access_token"]}
    except (httpx.HTTPError, KeyError, ValueError):
        raise HTTPException(401, "Sign in failed") from None


from api import catalogue, pilot, queries, sales, tally, ux

queries.register(app)

catalogue.register(app)

tally.register(app)

ux.register(app)

pilot.register(app)

sales.register(app)


class Rematch(Input):
    source: Name
    customer_id: int | None = None
    customer: Name | None = None


@app.post("/match")
def rematch(data: Rematch, db: DB):
    cid = data.customer_id
    if cid is None and data.customer:
        c = db.scalar(scoped(db, Customer).where(Customer.name == data.customer))
        cid = c.id if c else None
    cmap, cprods = customer_alias_map(db, cid, [data.source])
    pool_map = {p.id: p for p in candidates(db, data.source)}
    pool_map.update(cprods)
    return electrical.explain(
        data.source, list(pool_map.values()), db.info["bid"], customer_aliases=cmap
    )
