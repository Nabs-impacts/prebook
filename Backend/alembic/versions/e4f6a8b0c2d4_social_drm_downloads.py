from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e4f6a8b0c2d4"
down_revision: str | None = "a9d4e6f8b1c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE TYPE fulfillment_status AS ENUM ('pending', 'done', 'failed')")
    op.add_column(
        "orders",
        sa.Column(
            "fulfillment_status",
            postgresql.ENUM(
                "pending",
                "done",
                "failed",
                name="fulfillment_status",
                create_type=False,
            ),
            server_default=sa.text("'pending'::fulfillment_status"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_orders_fulfillment_status",
        "orders",
        ["fulfillment_status"],
        unique=False,
    )
    op.add_column(
        "download_tokens",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.add_column(
        "download_tokens",
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_download_tokens_created_at",
        "download_tokens",
        ["created_at"],
        unique=False,
    )
    op.create_table(
        "download_events",
        sa.Column("token_id", sa.UUID(), nullable=False),
        sa.Column("order_id", sa.UUID(), nullable=False),
        sa.Column("ip_hash", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
            name=op.f("fk_download_events_order_id_orders"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["token_id"],
            ["download_tokens.id"],
            name=op.f("fk_download_events_token_id_download_tokens"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_download_events")),
    )
    op.create_index(
        "ix_download_events_token_id_created_at",
        "download_events",
        ["token_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_download_events_order_id_created_at",
        "download_events",
        ["order_id", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_download_events_created_at"),
        "download_events",
        ["created_at"],
        unique=False,
    )
    op.create_unique_constraint(
        "uq_watermarked_files_order_id",
        "watermarked_files",
        ["order_id"],
    )
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'order_fulfillment_failed'")
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'download_token_regenerated'")
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'download_tokens_revoked'")
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'watermark_traced'")


def downgrade() -> None:
    op.drop_constraint(
        "uq_watermarked_files_order_id",
        "watermarked_files",
        type_="unique",
    )
    op.drop_index(
        op.f("ix_download_events_created_at"),
        table_name="download_events",
    )
    op.drop_index(
        "ix_download_events_order_id_created_at",
        table_name="download_events",
    )
    op.drop_index(
        "ix_download_events_token_id_created_at",
        table_name="download_events",
    )
    op.drop_table("download_events")
    op.drop_index("ix_download_tokens_created_at", table_name="download_tokens")
    op.drop_column("download_tokens", "revoked_at")
    op.drop_column("download_tokens", "created_at")
    op.drop_index("ix_orders_fulfillment_status", table_name="orders")
    op.drop_column("orders", "fulfillment_status")
    op.execute("DROP TYPE fulfillment_status")
