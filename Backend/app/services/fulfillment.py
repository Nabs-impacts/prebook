import logging
import secrets
from uuid import UUID

from app.models.enums import AdminAuditAction, FulfillmentStatus, OrderStatus
from app.models.watermarked_file import WatermarkedFile
from app.repositories.admin import AdminRepository
from app.repositories.download import DownloadRepository
from app.services.delivery import DeliveryTokenService
from app.services.storage import StorageBackend
from app.services.watermark import WatermarkContext, WatermarkService

logger = logging.getLogger("prebook.fulfillment")

WATERMARK_EXTENSION = ".pdf"


class FulfillmentService:
    def __init__(
        self,
        download_repository: DownloadRepository,
        admin_repository: AdminRepository,
        storage_backend: StorageBackend,
        watermark_service: WatermarkService,
        token_service: DeliveryTokenService,
    ) -> None:
        self._download_repository = download_repository
        self._admin_repository = admin_repository
        self._storage_backend = storage_backend
        self._watermark_service = watermark_service
        self._token_service = token_service

    async def fulfill(self, order_id: UUID) -> bool:
        data = await self._download_repository.get_order_delivery(order_id, for_update=True)
        if data is None:
            return False
        order, ebook = data.order, data.ebook
        if order.status is not OrderStatus.PAID:
            return False
        existing = await self._download_repository.get_watermarked_file(order.id)
        if order.fulfillment_status is FulfillmentStatus.DONE:
            return False
        if existing is None:
            if not ebook.pdf_storage_key:
                raise ValueError("Aucun PDF source n'est associé à cet ebook.")
            source = await self._storage_backend.read(ebook.pdf_storage_key)
            watermark_id = secrets.token_hex(16)
            context = WatermarkContext(
                watermark_id=watermark_id,
                buyer_name=order.buyer_name,
                buyer_email=order.buyer_email,
                order_reference=str(order.id)[:8],
                ebook_title=ebook.title,
            )
            watermarked = await self._watermark_service.create_watermarked_pdf(source, context)
            stored = await self._storage_backend.save_watermarked(
                watermarked,
                WATERMARK_EXTENSION,
            )
            existing = await self._download_repository.create_watermarked_file(
                WatermarkedFile(
                    order_id=order.id,
                    storage_key=stored.key,
                    watermark_id=watermark_id,
                )
            )
        token = await self._token_service.issue_token(order.id)
        await self._download_repository.commit()
        await self._token_service.send_delivery(order, ebook, token)
        order.fulfillment_status = FulfillmentStatus.DONE
        await self._download_repository.commit()
        logger.info(
            "order_fulfilled",
            extra={
                "extra_fields": {
                    "order_id": str(order.id),
                    "watermark_id": existing.watermark_id,
                }
            },
        )
        return True

    async def mark_failed(self, order_id: UUID, reason: str) -> None:
        data = await self._download_repository.get_order_delivery(order_id, for_update=True)
        if data is None:
            return
        order = data.order
        if order.status is not OrderStatus.PAID:
            return
        order.fulfillment_status = FulfillmentStatus.FAILED
        await self._admin_repository.add_audit_log(
            None,
            AdminAuditAction.ORDER_FULFILLMENT_FAILED,
            order.id,
            None,
            new_value={"reason": reason[:500]},
        )
        await self._download_repository.commit()
        logger.error(
            "order_fulfillment_failed",
            extra={"extra_fields": {"order_id": str(order.id)}},
        )
