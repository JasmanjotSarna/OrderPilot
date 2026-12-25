"""Phase 7 UX transformation: customer profile fields and order revision/source tracking."""

import sqlalchemy as sa
from alembic import op

revision = "v7_ux"
down_revision = "v6_tally"


def upgrade():
    op.add_column("customers", sa.Column("contact_person", sa.String(200), nullable=True))
    op.add_column("customers", sa.Column("phone", sa.String(60), nullable=True))
    op.add_column("customers", sa.Column("email", sa.String(200), nullable=True))
    op.add_column("customers", sa.Column("address", sa.String(500), nullable=True))
    op.add_column("customers", sa.Column("notes", sa.String(1000), nullable=True))
    op.add_column("orders", sa.Column("parent_order_id", sa.Integer(), nullable=True))
    op.add_column(
        "orders",
        sa.Column("source_type", sa.String(40), nullable=False, server_default="text"),
    )


def downgrade():
    raise RuntimeError("Restore pre-upgrade backup to reverse v7_ux schema.")
