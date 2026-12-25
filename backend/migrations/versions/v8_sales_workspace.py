"""Phase 5C/5D/5E: Business profiles, document sequences, price lists, quotations, and booklets."""

import sqlalchemy as sa
from alembic import op

revision = "v8_sales_workspace"
down_revision = "v7_ux"


def upgrade():
    op.create_table(
        "business_profiles",
        sa.Column(
            "business_id",
            sa.Integer(),
            sa.ForeignKey("businesses.id"),
            primary_key=True,
        ),
        sa.Column("legal_name", sa.String(200), nullable=False),
        sa.Column("trading_name", sa.String(200), nullable=True),
        sa.Column("business_type", sa.String(100), nullable=True),
        sa.Column("industry", sa.String(100), nullable=False, server_default="Electrical Wholesale"),
        sa.Column("gstin", sa.String(30), nullable=True),
        sa.Column("pan", sa.String(20), nullable=True),
        sa.Column("email", sa.String(200), nullable=True),
        sa.Column("phone", sa.String(60), nullable=True),
        sa.Column("whatsapp", sa.String(60), nullable=True),
        sa.Column("website", sa.String(200), nullable=True),
        sa.Column("address", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("banking", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("branding", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("doc_prefs", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("updated", sa.String(), nullable=False),
    )

    op.create_table(
        "document_sequences",
        sa.Column(
            "business_id",
            sa.Integer(),
            sa.ForeignKey("businesses.id"),
            primary_key=True,
        ),
        sa.Column("kind", sa.String(20), primary_key=True),
        sa.Column("year", sa.Integer(), primary_key=True),
        sa.Column("next_num", sa.Integer(), nullable=False, server_default="1"),
    )

    op.create_table(
        "price_lists",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False
        ),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False, server_default="dealer"),
        sa.Column("customer_id", sa.Integer(), nullable=True),
        sa.Column("discount_pct", sa.Numeric(6, 2, asdecimal=False), nullable=False, server_default="0"),
        sa.Column("min_margin_pct", sa.Numeric(6, 2, asdecimal=False), nullable=True),
        sa.Column("rules", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created", sa.String(), nullable=False),
        sa.UniqueConstraint("business_id", "name"),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_price_lists_biz", "price_lists", ["business_id"])

    op.create_table(
        "quotations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False
        ),
        sa.Column("number", sa.String(40), nullable=False),
        sa.Column("revision_no", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("parent_quotation_id", sa.Integer(), nullable=True),
        sa.Column("customer_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="Draft"),
        sa.Column("subject", sa.String(200), nullable=True),
        sa.Column("enquiry_ref", sa.String(120), nullable=True),
        sa.Column("valid_until", sa.String(30), nullable=True),
        sa.Column("currency", sa.String(10), nullable=False, server_default="INR"),
        sa.Column("tax_inclusive", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("charges", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("lines", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("totals", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("business_snapshot", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("customer_snapshot", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("notes", sa.String(2000), nullable=True),
        sa.Column("terms", sa.String(4000), nullable=True),
        sa.Column("converted_order_id", sa.Integer(), nullable=True),
        sa.Column("history", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_by", sa.String(), nullable=False),
        sa.Column("created", sa.String(), nullable=False),
        sa.Column("updated", sa.String(), nullable=False),
        sa.UniqueConstraint("business_id", "number"),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_quotations_biz_status", "quotations", ["business_id", "status", "id"])

    op.create_table(
        "catalogue_booklets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("subtitle", sa.String(300), nullable=True),
        sa.Column("doc_type", sa.String(60), nullable=False, server_default="catalogue"),
        sa.Column("template", sa.String(40), nullable=False, server_default="wholesale"),
        sa.Column("show_prices", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("customer_id", sa.Integer(), nullable=True),
        sa.Column("price_list_id", sa.Integer(), nullable=True),
        sa.Column("product_ids", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("options", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created", sa.String(), nullable=False),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_booklets_biz", "catalogue_booklets", ["business_id"])

    if op.get_bind().dialect.name == "postgresql":
        predicate = (
            "business_id=nullif(current_setting('pilot.tenant',true),'')::integer"
        )
        for tbl in (
            "business_profiles",
            "document_sequences",
            "price_lists",
            "quotations",
            "catalogue_booklets",
        ):
            op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {tbl} FORCE ROW LEVEL SECURITY")
            op.execute(
                f"CREATE POLICY tenant ON {tbl} USING ({predicate}) WITH CHECK ({predicate})"
            )


def downgrade():
    raise RuntimeError("Restore pre-upgrade backup to reverse v8_sales_workspace.")
