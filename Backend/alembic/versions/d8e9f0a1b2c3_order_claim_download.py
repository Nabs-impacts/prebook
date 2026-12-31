from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d8e9f0a1b2c3"
down_revision: str | None = "c7d4e8f1a2b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("orders", sa.Column("claim_token_hash", sa.String(length=64), nullable=True))
    op.add_column(
        "orders",
        sa.Column("claim_token_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("claim_token_used_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'order_delivery_resent'")
    op.execute("CREATE INDEX IF NOT EXISTS ix_coupons_created_at ON coupons (created_at)")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_coupons_created_at")
    op.drop_column("orders", "claim_token_used_at")
    op.drop_column("orders", "claim_token_expires_at")
    op.drop_column("orders", "claim_token_hash")
