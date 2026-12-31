from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.download_event import DownloadEvent
from app.models.download_token import DownloadToken
from app.models.ebook import Ebook
from app.models.order import Order
from app.models.watermarked_file import WatermarkedFile


@dataclass(frozen=True, slots=True)
class OrderDeliveryData:
    order: Order
    ebook: Ebook


@dataclass(frozen=True, slots=True)
class WatermarkTraceRow:
    watermarked_file: WatermarkedFile
    order: Order
    ebook: Ebook


class DownloadRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_order_delivery(
        self,
        order_id: UUID,
        for_update: bool = False,
    ) -> OrderDeliveryData | None:
        statement = (
            select(Order, Ebook).join(Ebook, Order.ebook_id == Ebook.id).where(Order.id == order_id)
        )
        if for_update:
            statement = statement.with_for_update(of=Order)
        row = (await self._session.execute(statement)).first()
        if row is None:
            return None
        return OrderDeliveryData(order=row[0], ebook=row[1])

    async def get_token_by_hash(self, token_hash: str) -> DownloadToken | None:
        statement = select(DownloadToken).where(DownloadToken.token_hash == token_hash)
        return await self._session.scalar(statement)

    async def consume_token(self, token_hash: str, now: datetime) -> DownloadToken | None:
        statement = (
            update(DownloadToken)
            .where(
                DownloadToken.token_hash == token_hash,
                DownloadToken.expires_at > now,
                DownloadToken.revoked_at.is_(None),
                DownloadToken.download_count < DownloadToken.max_downloads,
            )
            .values(download_count=DownloadToken.download_count + 1)
            .returning(DownloadToken)
        )
        result = await self._session.execute(statement)
        return result.scalar_one_or_none()

    async def create_token(self, token: DownloadToken) -> DownloadToken:
        self._session.add(token)
        await self._session.flush()
        await self._session.refresh(token)
        return token

    async def consume_claim_token(
        self,
        order_id: UUID,
        token_hash: str,
        now: datetime,
    ) -> bool:
        statement = (
            update(Order)
            .where(
                Order.id == order_id,
                Order.claim_token_hash == token_hash,
                Order.claim_token_used_at.is_(None),
                Order.claim_token_expires_at > now,
            )
            .values(claim_token_used_at=now)
        )
        result = await self._session.execute(statement)
        return int(getattr(result, "rowcount", 0) or 0) == 1

    async def revoke_tokens(self, order_id: UUID, now: datetime) -> int:
        statement = (
            update(DownloadToken)
            .where(
                DownloadToken.order_id == order_id,
                DownloadToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        result = await self._session.execute(statement)
        return int(getattr(result, "rowcount", 0) or 0)

    async def list_tokens(self, order_id: UUID) -> list[DownloadToken]:
        statement = (
            select(DownloadToken)
            .where(DownloadToken.order_id == order_id)
            .order_by(DownloadToken.id.desc())
        )
        result = await self._session.scalars(statement)
        return list(result)

    async def list_events(self, order_id: UUID) -> list[DownloadEvent]:
        statement = (
            select(DownloadEvent)
            .where(DownloadEvent.order_id == order_id)
            .order_by(DownloadEvent.created_at.desc(), DownloadEvent.id.desc())
        )
        result = await self._session.scalars(statement)
        return list(result)

    async def add_event(self, event: DownloadEvent) -> DownloadEvent:
        self._session.add(event)
        await self._session.flush()
        return event

    async def get_watermarked_file(self, order_id: UUID) -> WatermarkedFile | None:
        statement = select(WatermarkedFile).where(WatermarkedFile.order_id == order_id)
        return await self._session.scalar(statement)

    async def get_watermarked_file_by_watermark_id(
        self,
        watermark_id: str,
    ) -> WatermarkTraceRow | None:
        statement = (
            select(WatermarkedFile, Order, Ebook)
            .join(Order, WatermarkedFile.order_id == Order.id)
            .join(Ebook, Order.ebook_id == Ebook.id)
            .where(WatermarkedFile.watermark_id == watermark_id)
        )
        row = (await self._session.execute(statement)).first()
        if row is None:
            return None
        return WatermarkTraceRow(watermarked_file=row[0], order=row[1], ebook=row[2])

    async def create_watermarked_file(self, watermarked_file: WatermarkedFile) -> WatermarkedFile:
        self._session.add(watermarked_file)
        await self._session.flush()
        await self._session.refresh(watermarked_file)
        return watermarked_file

    async def delete_watermarked_files(self, order_id: UUID) -> list[str]:
        statement = select(WatermarkedFile).where(WatermarkedFile.order_id == order_id)
        files = list(await self._session.scalars(statement))
        keys = [file.storage_key for file in files]
        for file in files:
            await self._session.delete(file)
        await self._session.flush()
        return keys

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
