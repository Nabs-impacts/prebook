import logging
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.security import hash_token
from app.core.text import mask_email
from app.models.download_token import DownloadToken
from app.models.ebook import Ebook
from app.models.order import Order
from app.repositories.download import DownloadRepository
from app.services.email import DeliveryEmail, EmailSender

logger = logging.getLogger("prebook.delivery")


class DeliveryTokenService:
    def __init__(
        self,
        download_repository: DownloadRepository,
        email_sender: EmailSender,
        *,
        token_ttl_days: int,
        max_downloads: int,
        base_url: str,
    ) -> None:
        self._download_repository = download_repository
        self._email_sender = email_sender
        self._token_ttl_days = token_ttl_days
        self._max_downloads = max_downloads
        self._base_url = base_url.rstrip("/")

    async def issue_token(self, order_id: UUID) -> str:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(UTC) + timedelta(days=self._token_ttl_days)
        await self._download_repository.create_token(
            DownloadToken(
                order_id=order_id,
                token_hash=hash_token(token),
                expires_at=expires_at,
                max_downloads=self._max_downloads,
                download_count=0,
            )
        )
        return token

    def download_url(self, token: str) -> str:
        return f"{self._base_url}/downloads/{token}"

    async def send_delivery(self, order: Order, ebook: Ebook, token: str) -> None:
        message = DeliveryEmail(
            recipient=order.buyer_email,
            buyer_name=order.buyer_name,
            ebook_title=ebook.title,
            download_url=self.download_url(token),
        )
        try:
            await self._email_sender.send_delivery_email(message)
        except Exception as error:
            logger.error(
                "delivery_email_failed",
                extra={
                    "extra_fields": {
                        "order_id": str(order.id),
                        "email": mask_email(order.buyer_email),
                        "error": type(error).__name__,
                    }
                },
            )
            raise
        logger.info(
            "delivery_email_sent",
            extra={
                "extra_fields": {
                    "order_id": str(order.id),
                    "email": mask_email(order.buyer_email),
                }
            },
        )
