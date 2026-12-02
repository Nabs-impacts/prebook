from datetime import date
from uuid import UUID

from sqlalchemy import Date, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import UpdatedAtMixin, UUIDPrimaryKeyMixin


class DailyStat(UUIDPrimaryKeyMixin, UpdatedAtMixin, Base):
    __tablename__ = "daily_stats"
    __table_args__ = (
        Index(
            "uq_daily_stats_date_ebook_id",
            "date",
            "ebook_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
        ),
        Index("ix_daily_stats_date", "date"),
    )

    date: Mapped[date] = mapped_column(Date, nullable=False)
    ebook_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("ebooks.id", ondelete="SET NULL"),
        nullable=True,
    )
    page_views: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    unique_visitors: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    orders_created: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    orders_paid: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    orders_refunded: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    revenue: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
    refunded_amount: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )
