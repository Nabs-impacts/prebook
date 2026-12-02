from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import CreatedAtMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.download_token import DownloadToken
    from app.models.order import Order


class DownloadEvent(UUIDPrimaryKeyMixin, CreatedAtMixin, Base):
    __tablename__ = "download_events"
    __table_args__ = (
        Index("ix_download_events_token_id_created_at", "token_id", "created_at"),
        Index("ix_download_events_order_id_created_at", "order_id", "created_at"),
    )

    token_id: Mapped[UUID] = mapped_column(
        ForeignKey("download_tokens.id", ondelete="CASCADE"),
        nullable=False,
    )
    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
    )
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)

    token: Mapped["DownloadToken"] = relationship(lazy="raise")
    order: Mapped["Order"] = relationship(lazy="raise")
