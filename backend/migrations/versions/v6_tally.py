"""Phase 6 TallyPrime export profiles with tenant-scoped RLS."""

import sqlalchemy as sa
from alembic import op

revision = "v6_tally"
down_revision = "v5_phase45"


def upgrade():
    op.create_table(
        "export_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False
        ),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("voucher_type", sa.String(60), nullable=False, server_default="Sales Order"),
        sa.Column("default_ledger", sa.String(200), nullable=True),
        sa.Column("gst_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("unit_map", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("ledger_map", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("column_map", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("created", sa.String(), nullable=False),
        sa.UniqueConstraint("business_id", "name"),
        sqlite_autoincrement=True,
    )
    op.create_index("ix_export_profiles_biz", "export_profiles", ["business_id"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE export_profiles ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE export_profiles FORCE ROW LEVEL SECURITY")
        predicate = (
            "business_id=nullif(current_setting('pilot.tenant',true),'')::integer"
        )
        op.execute(
            f"CREATE POLICY tenant ON export_profiles USING ({predicate}) WITH CHECK ({predicate})"
        )


def downgrade():
    raise RuntimeError("Restore pre-upgrade backup to reverse Phase 6 schema.")
