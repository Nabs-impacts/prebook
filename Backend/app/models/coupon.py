from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import CouponType, enum_values
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.ebook import Ebook
    from app.models.order import Order


class Coupon(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "coupons"
    __table_args__ = (
        Index("ix_coupons_ebook_id", "ebook_id"),
        Index("ix_coupons_is_active", "is_active"),
        CheckConstraint(
            "(type = 'percent' AND value >= 1 AND value <= 100) OR (type = 'fixed' AND value > 0)",
            name="coupon_value_valid",
        ),
    )

    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    type: Mapped[CouponType] = mapped_column(
        Enum(
            CouponType,
            name="coupon_type",
            values_callable=enum_values,
            native_enum=True,
        ),
        nullable=False,
    )
    value: Mapped[int] = mapped_column(Integer, nullable=False)
    ebook_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("ebooks.id", ondelete="SET NULL"),
        nullable=True,
    )
    max_uses: Mapped[int | None] = mapped_column(Integer, nullable=True)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    ebook: Mapped["Ebook | None"] = relationship(lazy="raise")
    orders: Mapped[list["Order"]] = relationship(back_populates="coupon", lazy="raise")
