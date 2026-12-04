from collections.abc import Sequence

from alembic import op

revision: str = "f1a2b3c4d5e6"
down_revision: str | None = "b6e8f0a2c4d6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'admin_password_reset'")


def downgrade() -> None:
    pass
