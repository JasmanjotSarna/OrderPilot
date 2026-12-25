"""Persistent scheduling and PostgreSQL tenant isolation."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import DeclarativeBase

from api.schema_v2 import indexes, models, protected

revision = "v2_queue"
down_revision = "eeb3a0df6c9c"


def upgrade():
    bind = op.get_bind()

    class Schema(DeclarativeBase):
        pass

    for table in ("businesses", "products"):
        sa.Table(table, Schema.metadata, sa.Column("id", sa.Integer, primary_key=True))
    for cls in models(Schema):
        cls.__table__.create(bind)
    for table, cols in indexes.items():
        op.create_index("ix_scope_" + table, table, ["business_id", *cols])
    bind.execute(sa.text("INSERT INTO lanes(id,served) SELECT id,0 FROM businesses"))
    products = sa.table(
        "products",
        sa.column("id"),
        sa.column("business_id"),
        sa.column("sku"),
        sa.column("name"),
        sa.column("aliases", sa.JSON),
    )
    for p in bind.execute(sa.select(products)):
        for term in {
            " ".join(v.casefold().split()) for v in [p.name, p.sku, *p.aliases]
        }:
            bind.execute(
                Schema.metadata.tables["product_terms"]
                .insert()
                .values(business_id=p.business_id, product_id=p.id, term=term)
            )
    if bind.dialect.name == "postgresql":
        for table in protected:
            column = "id" if table == "businesses" else "business_id"
            predicate = (
                f"{column}=nullif(current_setting('pilot.tenant',true),'')::integer"
            )
            op.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
            op.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
            op.execute(
                f'CREATE POLICY tenant ON "{table}" USING ({predicate}) WITH CHECK ({predicate})'
            )


def downgrade():
    raise RuntimeError("Restore pre-migration backup to avoid discarding queued work")
