"""Queue schema frozen for migration 0002. Extend through new revisions."""

from sqlalchemy import JSON, Float, ForeignKey, Index, UniqueConstraint
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column as col


def models(base):
    class Job(base):
        __tablename__ = "jobs"
        id: Mapped[str] = col(primary_key=True)
        business_id: Mapped[int] = col(ForeignKey("businesses.id"))
        key: Mapped[str]
        source: Mapped[str]
        choices: Mapped[list] = col(JSON)
        provider: Mapped[str]
        status: Mapped[str]
        result: Mapped[int | None]
        attempts: Mapped[int] = col(default=0)
        created: Mapped[float] = col(Float)
        started: Mapped[float | None] = col(Float)
        finished: Mapped[float | None] = col(Float)
        duration: Mapped[float] = col(Float, default=0)
        tokens: Mapped[int] = col(default=0)
        __table_args__ = (
            UniqueConstraint("business_id", "key"),
            Index("job_status", "business_id", "status", "created"),
        )

    class Term(base):
        __tablename__ = "product_terms"
        business_id: Mapped[int] = col(ForeignKey("businesses.id"), primary_key=True)
        term: Mapped[str] = col(primary_key=True)
        product_id: Mapped[int] = col(
            ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
        )
        __table_args__ = (Index("term_product", "business_id", "product_id"),)

    class Receipt(base):
        __tablename__ = "receipts"
        business_id: Mapped[int] = col(ForeignKey("businesses.id"), primary_key=True)
        kind: Mapped[str] = col(primary_key=True)
        key: Mapped[str] = col(primary_key=True)
        created: Mapped[float] = col(Float)
        target: Mapped[str]
        digest: Mapped[str]
        __table_args__ = (Index("receipt_time", "business_id", "kind", "created"),)

    # Routing metadata only. Never put business names, order content or credentials here.
    class Lane(base):
        __tablename__ = "lanes"
        id: Mapped[int] = col(primary_key=True, autoincrement=False)
        served: Mapped[float] = col(Float, default=0)

    class Dispatch(base):
        __tablename__ = "dispatch"
        id: Mapped[str] = col(primary_key=True)
        tenant: Mapped[int]
        due: Mapped[float] = col(Float, index=True)
        lease: Mapped[str | None]
        __table_args__ = (Index("dispatch_tenant", "tenant", "due"),)

    class Capacity(base):
        __tablename__ = "capacity"
        id: Mapped[str] = col(primary_key=True)
        at: Mapped[float] = col(Float, index=True)
        tokens: Mapped[int]

    return Job, Term, Receipt, Lane, Dispatch, Capacity


indexes = {
    "orders": ("status", "created"),
    "audit": ("created",),
    "usage": ("created",),
    "attachments": ("order_id",),
    "exports": ("order_id",),
    "products": ("brand", "id"),
}
protected = [
    "memberships",
    "customers",
    "products",
    "orders",
    "exports",
    "attachments",
    "usage",
    "audit",
    "jobs",
    "product_terms",
    "receipts",
    "businesses",
]
