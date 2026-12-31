import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.models.download_event import DownloadEvent
from app.models.download_token import DownloadToken
from app.models.ebook import Ebook
from app.models.enums import FulfillmentStatus, OrderStatus
from app.models.order import Order
from app.models.watermarked_file import WatermarkedFile
from app.repositories.download import OrderDeliveryData, WatermarkTraceRow
from app.services.storage import StorageBackend, StoredFile

from tests.support_catalog import InMemoryEbookRepository, InMemoryOrderRepository


class InMemoryDownloadRepository:
    def __init__(
        self,
        order_repository: InMemoryOrderRepository,
        ebook_repository: InMemoryEbookRepository,
    ) -> None:
        self.order_repository = order_repository
        self.ebook_repository = ebook_repository
        self.tokens: dict[UUID, DownloadToken] = {}
        self.events: list[DownloadEvent] = []
        self.watermarked_files: dict[UUID, WatermarkedFile] = {}
        self._lock = asyncio.Lock()

    async def get_order_delivery(
        self,
        order_id: UUID,
        for_update: bool = False,
    ) -> OrderDeliveryData | None:
        order = self.order_repository.orders.get(order_id)
        if order is None:
            return None
        ebook = self.ebook_repository.ebooks.get(order.ebook_id)
        if ebook is None:
            return None
        return OrderDeliveryData(order=order, ebook=ebook)

    async def get_token_by_hash(self, token_hash: str) -> DownloadToken | None:
        for token in self.tokens.values():
            if token.token_hash == token_hash:
                return token
        return None

    async def consume_token(self, token_hash: str, now: datetime) -> DownloadToken | None:
        async with self._lock:
            token = await self.get_token_by_hash(token_hash)
            if token is None:
                return None
            if token.revoked_at is not None:
                return None
            if token.expires_at <= now:
                return None
            if token.download_count >= token.max_downloads:
                return None
            token.download_count += 1
            return token

    async def consume_claim_token(
        self,
        order_id: UUID,
        token_hash: str,
        now: datetime,
    ) -> bool:
        async with self._lock:
            order = self.order_repository.orders.get(order_id)
            if order is None:
                return False
            if order.claim_token_hash != token_hash:
                return False
            if order.claim_token_used_at is not None:
                return False
            if order.claim_token_expires_at is None or order.claim_token_expires_at <= now:
                return False
            order.claim_token_used_at = now
            return True

    async def create_token(self, token: DownloadToken) -> DownloadToken:
        token.id = uuid4()
        token.created_at = datetime.now(UTC)
        self.tokens[token.id] = token
        return token

    async def revoke_tokens(self, order_id: UUID, now: datetime) -> int:
        revoked = 0
        for token in self.tokens.values():
            if token.order_id == order_id and token.revoked_at is None:
                token.revoked_at = now
                revoked += 1
        return revoked

    async def revoke_all(self, order_id: UUID) -> None:
        await self.revoke_tokens(order_id, datetime.now(UTC))

    async def list_tokens(self, order_id: UUID) -> list[DownloadToken]:
        return [token for token in self.tokens.values() if token.order_id == order_id]

    async def list_events(self, order_id: UUID) -> list[DownloadEvent]:
        return [event for event in self.events if event.order_id == order_id]

    async def add_event(self, event: DownloadEvent) -> DownloadEvent:
        event.id = uuid4()
        event.created_at = datetime.now(UTC)
        self.events.append(event)
        return event

    async def get_watermarked_file(self, order_id: UUID) -> WatermarkedFile | None:
        return self.watermarked_files.get(order_id)

    async def get_watermarked_file_by_watermark_id(
        self,
        watermark_id: str,
    ) -> WatermarkTraceRow | None:
        for watermarked_file in self.watermarked_files.values():
            if watermarked_file.watermark_id != watermark_id:
                continue
            order = self.order_repository.orders.get(watermarked_file.order_id)
            if order is None:
                return None
            ebook = self.ebook_repository.ebooks.get(order.ebook_id)
            if ebook is None:
                return None
            return WatermarkTraceRow(
                watermarked_file=watermarked_file,
                order=order,
                ebook=ebook,
            )
        return None

    async def create_watermarked_file(
        self,
        watermarked_file: WatermarkedFile,
    ) -> WatermarkedFile:
        watermarked_file.id = uuid4()
        watermarked_file.created_at = datetime.now(UTC)
        self.watermarked_files[watermarked_file.order_id] = watermarked_file
        return watermarked_file

    async def delete_watermarked_files(self, order_id: UUID) -> list[str]:
        removed = self.watermarked_files.pop(order_id, None)
        if removed is None:
            return []
        return [removed.storage_key]

    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


class InMemoryStorageBackend(StorageBackend):
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.deleted: list[str] = []
        self.presigned_key: str | None = None

    async def save_pdf(self, content: bytes, extension: str) -> StoredFile:
        key = f"pdfs/{uuid4().hex}{extension}"
        self.files[key] = content
        return StoredFile(key=key, url=None)

    async def save_watermarked(self, content: bytes, extension: str) -> StoredFile:
        key = f"watermarked/{uuid4().hex}{extension}"
        self.files[key] = content
        return StoredFile(key=key, url=None)

    async def save_cover(self, content: bytes, extension: str) -> StoredFile:
        key = f"covers/{uuid4().hex}{extension}"
        self.files[key] = content
        return StoredFile(key=key, url=f"/media/{key}")

    async def read(self, key: str) -> bytes:
        return self.files[key]

    async def iter_download(self, key: str) -> AsyncIterator[bytes]:
        content = self.files[key]
        for start in range(0, len(content), 64 * 1024):
            yield content[start : start + 64 * 1024]

    async def delete(self, key: str) -> None:
        self.deleted.append(key)
        self.files.pop(key, None)


class PresignedStorageBackend(InMemoryStorageBackend):
    def __init__(self) -> None:
        super().__init__()
        self.presigned_ttl: int | None = None
        self.presigned_filename: str | None = None

    async def download_url(
        self,
        key: str,
        expires_in_seconds: int | None = None,
        filename: str | None = None,
    ) -> str | None:
        self.presigned_key = key
        self.presigned_ttl = expires_in_seconds
        self.presigned_filename = filename
        return f"https://r2.test/{key}?expires={expires_in_seconds}"


def build_order(
    ebook: Ebook,
    *,
    email: str = "buyer@example.com",
    name: str = "Acheteur Test",
    status: OrderStatus = OrderStatus.PAID,
    fulfillment_status: FulfillmentStatus = FulfillmentStatus.PENDING,
) -> Order:
    order = Order(
        buyer_email=email,
        buyer_name=name,
        ebook_id=ebook.id,
        amount=ebook.price,
        currency="XOF",
        status=status,
        provider="fake",
        fulfillment_status=fulfillment_status,
    )
    order.id = uuid4()
    order.created_at = datetime.now(UTC)
    return order


def build_pdf_bytes(text: str = "Contenu de test") -> bytes:
    from io import BytesIO

    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    document = canvas.Canvas(buffer, pagesize=(300, 400))
    document.setFont("Helvetica", 12)
    document.drawString(40, 300, text)
    document.showPage()
    document.setFont("Helvetica", 12)
    document.drawString(40, 300, f"{text} page 2")
    document.showPage()
    document.save()
    return buffer.getvalue()
