import hashlib
import logging
import re
import secrets
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import BadRequestError, ConflictError, NotFoundError, TooManyRequestsError
from app.core.security import hash_token
from app.core.text import mask_email
from app.models.download_event import DownloadEvent
from app.models.download_token import DownloadToken
from app.models.enums import AdminAuditAction, FulfillmentStatus, OrderStatus
from app.models.watermarked_file import WatermarkedFile
from app.repositories.admin import AdminRepository
from app.repositories.download import DownloadRepository
from app.repositories.download_rate_limit import DownloadRateLimitRepository
from app.schemas.download import (
    AdminDownloadEventRead,
    AdminDownloadTokenRead,
    AdminOrderDownloadsResponse,
    WatermarkTraceResponse,
)
from app.services.delivery import DeliveryTokenService
from app.services.fulfillment import FulfillmentService
from app.services.storage import StorageBackend
from app.services.watermark import WatermarkContext, WatermarkService

logger = logging.getLogger("prebook.downloads")

PDF_EXTENSION = ".pdf"
FILENAME_SAFE_PATTERN = re.compile(r"[^a-zA-Z0-9._-]+")
CLAIM_DOWNLOAD_TOKEN_TTL = timedelta(minutes=30)


@dataclass(frozen=True, slots=True)
class DownloadTarget:
    redirect_url: str | None
    stream: AsyncIterator[bytes] | None
    filename: str


class DownloadService:
    def __init__(
        self,
        download_repository: DownloadRepository,
        download_rate_limit_repository: DownloadRateLimitRepository,
        admin_repository: AdminRepository,
        storage_backend: StorageBackend,
        watermark_service: WatermarkService,
        token_service: DeliveryTokenService,
        *,
        resend_rate_limit_attempts: int,
        resend_rate_limit_window_seconds: int,
        download_rate_limit_attempts: int,
        download_rate_limit_window_seconds: int,
        presigned_ttl_seconds: int,
        max_trace_bytes: int,
        ip_hash_salt: str,
    ) -> None:
        self._download_repository = download_repository
        self._download_rate_limit_repository = download_rate_limit_repository
        self._admin_repository = admin_repository
        self._storage_backend = storage_backend
        self._watermark_service = watermark_service
        self._token_service = token_service
        self._resend_rate_limit_attempts = resend_rate_limit_attempts
        self._resend_rate_limit_window_seconds = resend_rate_limit_window_seconds
        self._download_rate_limit_attempts = download_rate_limit_attempts
        self._download_rate_limit_window_seconds = download_rate_limit_window_seconds
        self._presigned_ttl_seconds = presigned_ttl_seconds
        self._max_trace_bytes = max_trace_bytes
        self._ip_hash_salt = ip_hash_salt

    def _fulfillment(self) -> FulfillmentService:
        return FulfillmentService(
            self._download_repository,
            self._admin_repository,
            self._storage_backend,
            self._watermark_service,
            self._token_service,
        )

    async def claim_download(
        self,
        order_id: UUID,
        token: str,
        ip: str,
    ) -> str:
        attempts = await self._download_rate_limit_repository.hit_download_ip(
            ip,
            self._download_rate_limit_window_seconds,
        )
        if attempts > self._download_rate_limit_attempts:
            raise TooManyRequestsError()
        data = await self._download_repository.get_order_delivery(order_id)
        if data is None:
            raise NotFoundError("Commande introuvable.")
        order = data.order
        if order.status is not OrderStatus.PAID:
            raise ConflictError("La commande doit être payée pour télécharger.")
        now = datetime.now(UTC)
        if order.claim_token_used_at is not None:
            raise ConflictError("Ce téléchargement a déjà été utilisé.")
        if order.claim_token_hash is None or order.claim_token_hash != hash_token(token):
            raise NotFoundError("Lien de téléchargement invalide.")
        if order.claim_token_expires_at is None or order.claim_token_expires_at <= now:
            raise ConflictError("Le lien de téléchargement a expiré.")
        if order.fulfillment_status is not FulfillmentStatus.DONE:
            raise ConflictError("Le fichier est encore en préparation.")
        if await self._download_repository.get_watermarked_file(order.id) is None:
            raise ConflictError("Le fichier est encore en préparation.")
        consumed = await self._download_repository.consume_claim_token(
            order.id,
            order.claim_token_hash,
            now,
        )
        if not consumed:
            raise ConflictError("Ce téléchargement a déjà été utilisé.")
        raw_token = secrets.token_urlsafe(32)
        await self._download_repository.create_token(
            DownloadToken(
                order_id=order.id,
                token_hash=hash_token(raw_token),
                expires_at=now + CLAIM_DOWNLOAD_TOKEN_TTL,
                max_downloads=1,
                download_count=0,
            )
        )
        await self._download_repository.commit()
        logger.info(
            "order_claim_download_issued",
            extra={
                "extra_fields": {
                    "order_id": str(order.id),
                    "email": mask_email(order.buyer_email),
                }
            },
        )
        return self._token_service.download_url(raw_token)

    async def request_download(
        self,
        token: str,
        ip: str,
        user_agent: str | None,
    ) -> DownloadTarget:
        attempts = await self._download_rate_limit_repository.hit_download_ip(
            ip,
            self._download_rate_limit_window_seconds,
        )
        if attempts > self._download_rate_limit_attempts:
            raise TooManyRequestsError()
        now = datetime.now(UTC)
        consumed = await self._download_repository.consume_token(hash_token(token), now)
        if consumed is None:
            raise NotFoundError("Lien de téléchargement invalide ou expiré.")
        await self._download_repository.add_event(
            DownloadEvent(
                token_id=consumed.id,
                order_id=consumed.order_id,
                ip_hash=self._hash_ip(ip),
                user_agent=user_agent[:512] if user_agent else None,
            )
        )
        await self._download_repository.commit()
        data = await self._download_repository.get_order_delivery(consumed.order_id)
        if data is None:
            raise NotFoundError("Lien de téléchargement invalide ou expiré.")
        watermarked = await self._download_repository.get_watermarked_file(data.order.id)
        if watermarked is None:
            raise NotFoundError("Lien de téléchargement invalide ou expiré.")
        filename = self._filename(data.ebook.title)
        redirect_url = await self._storage_backend.download_url(
            watermarked.storage_key,
            self._presigned_ttl_seconds,
            filename,
        )
        if redirect_url is not None:
            return DownloadTarget(redirect_url=redirect_url, stream=None, filename=filename)
        return DownloadTarget(
            redirect_url=None,
            stream=self._storage_backend.iter_download(watermarked.storage_key),
            filename=filename,
        )

    async def resend(self, order_public_id: UUID, email: str, ip: str) -> None:
        ip_attempts = await self._download_rate_limit_repository.hit_ip(
            ip,
            self._resend_rate_limit_window_seconds,
        )
        order_attempts = await self._download_rate_limit_repository.hit_order(
            order_public_id,
            self._resend_rate_limit_window_seconds,
        )
        if (
            ip_attempts > self._resend_rate_limit_attempts
            or order_attempts > self._resend_rate_limit_attempts
        ):
            raise TooManyRequestsError()
        data = await self._download_repository.get_order_delivery(order_public_id)
        if data is None:
            return
        order, ebook = data.order, data.ebook
        if order.status is not OrderStatus.PAID:
            return
        if order.buyer_email.strip().lower() != email.strip().lower():
            return
        if order.fulfillment_status is not FulfillmentStatus.DONE:
            try:
                await self._fulfillment().fulfill(order.id)
            except Exception as error:
                logger.error(
                    "resend_delivery_fulfillment_failed",
                    extra={
                        "extra_fields": {
                            "order_id": str(order.id),
                            "error": type(error).__name__,
                        }
                    },
                )
            return
        watermarked = await self._download_repository.get_watermarked_file(order.id)
        if watermarked is None:
            return
        await self._download_repository.revoke_tokens(order.id, datetime.now(UTC))
        token = await self._token_service.issue_token(order.id)
        await self._download_repository.commit()
        await self._token_service.send_delivery(order, ebook, token)

    async def admin_resend_delivery(
        self,
        actor_id: UUID,
        order_id: UUID,
        ip: str | None,
    ) -> None:
        data = await self._download_repository.get_order_delivery(order_id, for_update=True)
        if data is None:
            raise NotFoundError("Commande introuvable.")
        order, ebook = data.order, data.ebook
        if order.status is not OrderStatus.PAID:
            raise ConflictError("La commande doit être payée pour renvoyer la livraison.")
        if order.fulfillment_status is FulfillmentStatus.DONE:
            await self._download_repository.revoke_tokens(order.id, datetime.now(UTC))
            token = await self._token_service.issue_token(order.id)
            await self._download_repository.commit()
            await self._token_service.send_delivery(order, ebook, token)
        else:
            fulfilled = await self._fulfillment().fulfill(order.id)
            if not fulfilled:
                raise ConflictError("La livraison ne peut pas être renvoyée pour cette commande.")
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.ORDER_DELIVERY_RESENT,
            order.id,
            ip,
        )
        await self._download_repository.commit()

    async def list_admin_downloads(self, order_id: UUID) -> AdminOrderDownloadsResponse:
        data = await self._download_repository.get_order_delivery(order_id)
        if data is None:
            raise NotFoundError("Commande introuvable.")
        tokens = await self._download_repository.list_tokens(order_id)
        events = await self._download_repository.list_events(order_id)
        return AdminOrderDownloadsResponse(
            tokens=[AdminDownloadTokenRead.model_validate(token) for token in tokens],
            events=[AdminDownloadEventRead.model_validate(event) for event in events],
        )

    async def regenerate(
        self,
        actor_id: UUID,
        order_id: UUID,
        ip: str | None,
    ) -> AdminOrderDownloadsResponse:
        data = await self._download_repository.get_order_delivery(order_id, for_update=True)
        if data is None:
            raise NotFoundError("Commande introuvable.")
        order, ebook = data.order, data.ebook
        if order.status is not OrderStatus.PAID:
            raise ConflictError("La commande doit être payée pour régénérer le fichier.")
        await self._download_repository.revoke_tokens(order.id, datetime.now(UTC))
        obsolete_keys = await self._download_repository.delete_watermarked_files(order.id)
        await self._download_repository.commit()
        for key in obsolete_keys:
            await self._storage_backend.delete(key)
        if not ebook.pdf_storage_key:
            raise BadRequestError("Aucun PDF source n'est associé à cet ebook.")
        source = await self._storage_backend.read(ebook.pdf_storage_key)
        watermark_id = secrets.token_hex(16)
        watermarked = await self._watermark_service.create_watermarked_pdf(
            source,
            WatermarkContext(
                watermark_id=watermark_id,
                buyer_name=order.buyer_name,
                buyer_email=order.buyer_email,
                order_reference=str(order.id)[:8],
                ebook_title=ebook.title,
            ),
        )
        stored = await self._storage_backend.save_watermarked(watermarked, PDF_EXTENSION)
        await self._download_repository.create_watermarked_file(
            WatermarkedFile(
                order_id=order.id,
                storage_key=stored.key,
                watermark_id=watermark_id,
            )
        )
        token = await self._token_service.issue_token(order.id)
        order.fulfillment_status = FulfillmentStatus.DONE
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.DOWNLOAD_TOKEN_REGENERATED,
            order.id,
            ip,
            new_value={"watermark_id": watermark_id},
        )
        await self._download_repository.commit()
        await self._token_service.send_delivery(order, ebook, token)
        return await self.list_admin_downloads(order.id)

    async def revoke(self, actor_id: UUID, order_id: UUID, ip: str | None) -> None:
        data = await self._download_repository.get_order_delivery(order_id)
        if data is None:
            raise NotFoundError("Commande introuvable.")
        revoked = await self._download_repository.revoke_tokens(
            order_id,
            datetime.now(UTC),
        )
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.DOWNLOAD_TOKENS_REVOKED,
            order_id,
            ip,
            new_value={"revoked": revoked},
        )
        await self._download_repository.commit()

    async def trace(
        self,
        actor_id: UUID,
        content: bytes,
        ip: str | None,
    ) -> WatermarkTraceResponse:
        if len(content) > self._max_trace_bytes:
            raise BadRequestError("Le PDF suspect dépasse la taille maximale autorisée.")
        if not content:
            raise BadRequestError("Le fichier fourni est vide.")
        watermark_id = await self._watermark_service.trace_watermark_id(content)
        if watermark_id is None:
            await self._admin_repository.add_audit_log(
                actor_id,
                AdminAuditAction.WATERMARK_TRACED,
                None,
                ip,
                new_value={"found": False},
            )
            await self._download_repository.commit()
            return WatermarkTraceResponse(
                found=False,
                watermark_id=None,
                order_id=None,
                buyer_name=None,
                buyer_email=None,
                ebook_title=None,
                ordered_at=None,
            )
        row = await self._download_repository.get_watermarked_file_by_watermark_id(watermark_id)
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.WATERMARK_TRACED,
            row.order.id if row is not None else None,
            ip,
            new_value={"found": row is not None, "watermark_id": watermark_id},
        )
        await self._download_repository.commit()
        if row is None:
            return WatermarkTraceResponse(
                found=False,
                watermark_id=watermark_id,
                order_id=None,
                buyer_name=None,
                buyer_email=None,
                ebook_title=None,
                ordered_at=None,
            )
        return WatermarkTraceResponse(
            found=True,
            watermark_id=watermark_id,
            order_id=row.order.id,
            buyer_name=row.order.buyer_name,
            buyer_email=row.order.buyer_email,
            ebook_title=row.ebook.title,
            ordered_at=row.order.created_at,
        )

    def _hash_ip(self, ip: str) -> str:
        return hashlib.sha256(f"{ip}:{self._ip_hash_salt}".encode()).hexdigest()

    def _filename(self, title: str) -> str:
        compact = FILENAME_SAFE_PATTERN.sub("-", title.strip()).strip("-")
        if not compact:
            compact = "ebook"
        return f"{compact[:80]}{PDF_EXTENSION}"
