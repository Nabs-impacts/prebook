from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c7d4e8f1a2b3"
down_revision: str | None = "f1a2b3c4d5e6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    coupon_type = sa.Enum("percent", "fixed", name="coupon_type")
    op.create_table(
        "coupons",
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("type", coupon_type, nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.Column("ebook_id", sa.UUID(), nullable=True),
        sa.Column("max_uses", sa.Integer(), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(type = 'percent' AND value >= 1 AND value <= 100) "
            "OR (type = 'fixed' AND value > 0)",
            name=op.f("ck_coupons_coupon_value_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["ebook_id"],
            ["ebooks.id"],
            name=op.f("fk_coupons_ebook_id_ebooks"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_coupons")),
        sa.UniqueConstraint("code", name=op.f("uq_coupons_code")),
    )
    op.create_index("ix_coupons_ebook_id", "coupons", ["ebook_id"], unique=False)
    op.create_index("ix_coupons_is_active", "coupons", ["is_active"], unique=False)

    op.add_column(
        "orders",
        sa.Column("coupon_id", sa.UUID(), nullable=True),
    )
    op.add_column(
        "orders",
        sa.Column("original_amount", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "orders",
        sa.Column("discount_amount", sa.Integer(), server_default="0", nullable=False),
    )
    op.execute("UPDATE orders SET original_amount = amount")
    op.create_foreign_key(
        op.f("fk_orders_coupon_id_coupons"),
        "orders",
        "coupons",
        ["coupon_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_orders_coupon_id", "orders", ["coupon_id"], unique=False)
    op.create_check_constraint(
        op.f("ck_orders_original_amount_non_negative"),
        "orders",
        "original_amount >= 0",
    )
    op.create_check_constraint(
        op.f("ck_orders_discount_amount_non_negative"),
        "orders",
        "discount_amount >= 0",
    )

    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'coupon_created'")
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'coupon_updated'")
    op.execute("ALTER TYPE admin_audit_action ADD VALUE IF NOT EXISTS 'coupon_deleted'")


def downgrade() -> None:
    op.drop_constraint(op.f("ck_orders_discount_amount_non_negative"), "orders", type_="check")
    op.drop_constraint(op.f("ck_orders_original_amount_non_negative"), "orders", type_="check")
    op.drop_index("ix_orders_coupon_id", table_name="orders")
    op.drop_constraint(op.f("fk_orders_coupon_id_coupons"), "orders", type_="foreignkey")
    op.drop_column("orders", "discount_amount")
    op.drop_column("orders", "original_amount")
    op.drop_column("orders", "coupon_id")
    op.drop_index("ix_coupons_is_active", table_name="coupons")
    op.drop_index("ix_coupons_ebook_id", table_name="coupons")
    op.drop_table("coupons")
    op.execute("DROP TYPE IF EXISTS coupon_type")
