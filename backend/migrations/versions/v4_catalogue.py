"""Tenant-scoped import logs, product attributes and order list indexes."""

import sqlalchemy as sa
from alembic import op

revision = "v4_catalogue"
down_revision = "v2_queue"


def upgrade():
    op.add_column(
        "products", sa.Column("details", sa.JSON(), nullable=False, server_default="{}")
    )
    op.add_column(
        "products",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column("products", sa.Column("barcode", sa.String(200)))
    op.create_index("uq_barcode", "products", ["business_id", "barcode"], unique=True)
    op.create_index("order_timeline", "orders", ["business_id", "created", "id"])
    op.create_index("catalogue_page", "products", ["business_id", "id"])
    op.create_table(
        "imports",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column(
            "business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False
        ),
        sa.Column("created", sa.String(), nullable=False),
        sa.Column("report", sa.JSON(), nullable=False),
    )
    op.create_index("import_history", "imports", ["business_id", "created"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE imports ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE imports FORCE ROW LEVEL SECURITY")
        predicate = (
            "business_id=nullif(current_setting('pilot.tenant',true),'')::integer"
        )
        op.execute(
            f"CREATE POLICY tenant ON imports USING ({predicate}) WITH CHECK ({predicate})"
        )


def downgrade():
    raise RuntimeError(
        "Restore the pre-upgrade backup to preserve import and catalogue history"
    )
