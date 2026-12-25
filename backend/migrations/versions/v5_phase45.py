"""Phase 4.5 hardening: trigram search indexes, brand index, and customer-specific aliases."""

import sqlalchemy as sa
from alembic import op

revision = "v5_phase45"
down_revision = "v4_catalogue"


def upgrade():
    op.create_index("ix_products_brand", "products", ["business_id", "brand"])
    op.create_table(
        "customer_aliases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False
        ),
        sa.Column("customer_id", sa.Integer(), nullable=False),
        sa.Column(
            "product_id",
            sa.Integer(),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("alias", sa.String(200), nullable=False),
        sa.Column("norm_alias", sa.String(200), nullable=False),
        sa.Column("spec_alias", sa.String(200), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by", sa.String(), nullable=False),
        sa.Column("created", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["business_id", "customer_id"],
            ["customers.business_id", "customers.id"],
            ondelete="CASCADE",
        ),
        sqlite_autoincrement=True,
    )
    op.create_index(
        "ix_customer_aliases_lookup",
        "customer_aliases",
        ["business_id", "customer_id", "norm_alias", "active"],
    )
    op.create_index(
        "ix_customer_aliases_spec",
        "customer_aliases",
        ["business_id", "customer_id", "spec_alias", "active"],
    )
    op.create_index(
        "ix_customer_aliases_product",
        "customer_aliases",
        ["business_id", "product_id"],
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_products_name_trgm ON products USING gin (name gin_trgm_ops)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_products_sku_trgm ON products USING gin (sku gin_trgm_ops)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_products_brand_trgm ON products USING gin (brand gin_trgm_ops)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_products_barcode_trgm ON products USING gin (barcode gin_trgm_ops)"
        )
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_terms_term_trgm ON product_terms USING gin (term gin_trgm_ops)"
        )
        op.execute("ALTER TABLE customer_aliases ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE customer_aliases FORCE ROW LEVEL SECURITY")
        predicate = (
            "business_id=nullif(current_setting('pilot.tenant',true),'')::integer"
        )
        op.execute(
            f"CREATE POLICY tenant ON customer_aliases USING ({predicate}) WITH CHECK ({predicate})"
        )


def downgrade():
    raise RuntimeError("Restore the pre-upgrade backup to reverse Phase 4.5 schema.")
