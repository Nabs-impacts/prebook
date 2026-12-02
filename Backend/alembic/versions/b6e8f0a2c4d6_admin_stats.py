from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b6e8f0a2c4d6"
down_revision: str | None = "e4f6a8b0c2d4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "orders",
        sa.Column("payment_method_used", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("net_amount", sa.Integer(), nullable=True),
    )
    op.create_index("ix_orders_status", "orders", ["status"], unique=False)
    op.create_index("ix_page_views_path", "page_views", ["path"], unique=False)
    op.create_index(
        "ix_page_views_created_at_referrer",
        "page_views",
        ["created_at", "referrer"],
        unique=False,
    )
    op.create_table(
        "daily_stats",
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("ebook_id", sa.UUID(), nullable=True),
        sa.Column(
            "page_views",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "unique_visitors",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "orders_created",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "orders_paid",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "orders_refunded",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "revenue",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "refunded_amount",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["ebook_id"],
            ["ebooks.id"],
            name=op.f("fk_daily_stats_ebook_id_ebooks"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_daily_stats")),
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_daily_stats_date_ebook_id "
        "ON daily_stats (date, ebook_id) NULLS NOT DISTINCT"
    )
    op.create_index("ix_daily_stats_date", "daily_stats", ["date"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_daily_stats_date", table_name="daily_stats")
    op.drop_index("uq_daily_stats_date_ebook_id", table_name="daily_stats")
    op.drop_table("daily_stats")
    op.drop_index("ix_page_views_created_at_referrer", table_name="page_views")
    op.drop_index("ix_page_views_path", table_name="page_views")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_column("orders", "net_amount")
    op.drop_column("orders", "payment_method_used")
