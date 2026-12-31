from dataclasses import dataclass
from datetime import UTC, datetime
from math import ceil
from typing import Any
from uuid import UUID

from app.core.errors import BadRequestError, ConflictError, NotFoundError, TooManyRequestsError
from app.models.coupon import Coupon
from app.models.enums import AdminAuditAction, CouponType
from app.repositories.admin import AdminRepository
from app.repositories.coupon import CouponRepository
from app.repositories.coupon_rate_limit import CouponRateLimitRepository
from app.repositories.ebook import EbookRepository
from app.schemas.coupon import (
    CouponCreate,
    CouponListResponse,
    CouponRead,
    CouponUpdate,
    CouponValidateRequest,
    CouponValidationResponse,
    normalize_coupon_code,
)

COUPON_INVALID_MESSAGE = "Code promo invalide ou expiré."


@dataclass(frozen=True, slots=True)
class CouponPricing:
    original_amount: int
    discount_amount: int
    total: int


def to_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def validate_coupon_for_ebook(
    coupon: Coupon | None,
    ebook_id: UUID,
    active_uses: int,
    now: datetime,
) -> Coupon:
    if coupon is None or not coupon.is_active:
        raise BadRequestError(COUPON_INVALID_MESSAGE)
    starts_at = to_utc(coupon.starts_at)
    if starts_at is not None and starts_at > now:
        raise BadRequestError(COUPON_INVALID_MESSAGE)
    expires_at = to_utc(coupon.expires_at)
    if expires_at is not None and expires_at <= now:
        raise BadRequestError(COUPON_INVALID_MESSAGE)
    if coupon.ebook_id is not None and coupon.ebook_id != ebook_id:
        raise BadRequestError(COUPON_INVALID_MESSAGE)
    if coupon.max_uses is not None and active_uses >= coupon.max_uses:
        raise BadRequestError(COUPON_INVALID_MESSAGE)
    return coupon


def compute_coupon_pricing(original_amount: int, coupon: Coupon) -> CouponPricing:
    if coupon.type is CouponType.PERCENT:
        discount = (original_amount * coupon.value + 50) // 100
    else:
        discount = coupon.value
    discount = min(max(discount, 0), original_amount)
    return CouponPricing(
        original_amount=original_amount,
        discount_amount=discount,
        total=original_amount - discount,
    )


class CouponService:
    def __init__(
        self,
        coupon_repository: CouponRepository,
        ebook_repository: EbookRepository,
        admin_repository: AdminRepository,
        rate_limit_repository: CouponRateLimitRepository,
        *,
        rate_limit_attempts: int,
        rate_limit_window_seconds: int,
    ) -> None:
        self._coupon_repository = coupon_repository
        self._ebook_repository = ebook_repository
        self._admin_repository = admin_repository
        self._rate_limit_repository = rate_limit_repository
        self._rate_limit_attempts = rate_limit_attempts
        self._rate_limit_window_seconds = rate_limit_window_seconds

    async def validate_public(
        self,
        data: CouponValidateRequest,
        ip: str,
    ) -> CouponValidationResponse:
        attempts = await self._rate_limit_repository.hit(
            ip,
            self._rate_limit_window_seconds,
        )
        if attempts > self._rate_limit_attempts:
            raise TooManyRequestsError()
        ebook = await self._ebook_repository.get_by_slug(
            data.ebook_slug,
            published_only=True,
        )
        if ebook is None:
            raise NotFoundError("Ebook introuvable.")
        now = datetime.now(UTC)
        coupon = await self._coupon_repository.get_by_code(data.code)
        if coupon is None:
            raise BadRequestError(COUPON_INVALID_MESSAGE)
        active_uses = await self._coupon_repository.count_active_uses(coupon.id, now)
        coupon = validate_coupon_for_ebook(coupon, ebook.id, active_uses, now)
        pricing = compute_coupon_pricing(ebook.price, coupon)
        return CouponValidationResponse(
            code=coupon.code,
            original=pricing.original_amount,
            discount=pricing.discount_amount,
            total=pricing.total,
            original_amount=pricing.original_amount,
            discount_amount=pricing.discount_amount,
        )

    async def list_coupons(self, page: int, page_size: int) -> CouponListResponse:
        offset = (page - 1) * page_size
        rows = await self._coupon_repository.list_admin(offset, page_size)
        total = await self._coupon_repository.count_admin()
        now = datetime.now(UTC)
        usage = await self._coupon_repository.count_active_uses_by_coupons(
            [row.coupon.id for row in rows],
            now,
        )
        items = [
            self._read(row.coupon, row.ebook_title, usage.get(row.coupon.id, 0)) for row in rows
        ]
        return CouponListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=ceil(total / page_size) if total else 0,
        )

    async def get_coupon(self, coupon_id: UUID) -> CouponRead:
        coupon = await self._coupon_repository.get_by_id(coupon_id)
        if coupon is None:
            raise NotFoundError("Coupon introuvable.")
        ebook_title = await self._ebook_title(coupon.ebook_id)
        uses = await self._coupon_repository.count_active_uses(
            coupon.id,
            datetime.now(UTC),
        )
        return self._read(coupon, ebook_title, uses)

    async def create_coupon(
        self,
        actor_id: UUID,
        data: CouponCreate,
        ip: str | None,
    ) -> CouponRead:
        existing = await self._coupon_repository.get_by_code(data.code)
        if existing is not None:
            raise ConflictError("Un coupon existe déjà avec ce code.")
        ebook_title = await self._validate_ebook(data.ebook_id)
        self._validate_fields(data.type, data.value, data.starts_at, data.expires_at)
        coupon = Coupon(
            code=data.code,
            type=data.type,
            value=data.value,
            ebook_id=data.ebook_id,
            max_uses=data.max_uses,
            starts_at=to_utc(data.starts_at),
            expires_at=to_utc(data.expires_at),
            is_active=data.is_active,
        )
        created = await self._coupon_repository.create(coupon)
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.COUPON_CREATED,
            created.id,
            ip,
            target_key=created.code,
            new_value=self._audit_value(created),
        )
        await self._coupon_repository.commit()
        return self._read(created, ebook_title, 0)

    async def update_coupon(
        self,
        actor_id: UUID,
        coupon_id: UUID,
        data: CouponUpdate,
        ip: str | None,
    ) -> CouponRead:
        coupon = await self._coupon_repository.get_by_id(coupon_id, for_update=True)
        if coupon is None:
            raise NotFoundError("Coupon introuvable.")
        old_value = self._audit_value(coupon)
        fields = data.model_fields_set

        if "code" in fields:
            if data.code is None:
                raise BadRequestError("Code promo invalide.")
            existing = await self._coupon_repository.get_by_code(data.code)
            if existing is not None and existing.id != coupon.id:
                raise ConflictError("Un coupon existe déjà avec ce code.")
            coupon.code = data.code
        if "type" in fields:
            if data.type is None:
                raise BadRequestError("Type de coupon invalide.")
            coupon.type = data.type
        if "value" in fields:
            if data.value is None:
                raise BadRequestError("Valeur de coupon invalide.")
            coupon.value = data.value
        if "ebook_id" in fields:
            await self._validate_ebook(data.ebook_id)
            coupon.ebook_id = data.ebook_id
        if "max_uses" in fields:
            if data.max_uses is not None and data.max_uses < 1:
                raise BadRequestError("Nombre d'utilisations invalide.")
            coupon.max_uses = data.max_uses
        if "starts_at" in fields:
            coupon.starts_at = to_utc(data.starts_at)
        if "expires_at" in fields:
            coupon.expires_at = to_utc(data.expires_at)
        if "is_active" in fields:
            if data.is_active is None:
                raise BadRequestError("Statut du coupon invalide.")
            coupon.is_active = data.is_active

        self._validate_fields(
            coupon.type,
            coupon.value,
            coupon.starts_at,
            coupon.expires_at,
        )
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.COUPON_UPDATED,
            coupon.id,
            ip,
            target_key=coupon.code,
            old_value=old_value,
            new_value=self._audit_value(coupon),
        )
        await self._coupon_repository.commit()
        ebook_title = await self._ebook_title(coupon.ebook_id)
        uses = await self._coupon_repository.count_active_uses(
            coupon.id,
            datetime.now(UTC),
        )
        return self._read(coupon, ebook_title, uses)

    async def delete_coupon(
        self,
        actor_id: UUID,
        coupon_id: UUID,
        ip: str | None,
    ) -> None:
        coupon = await self._coupon_repository.get_by_id(coupon_id, for_update=True)
        if coupon is None:
            raise NotFoundError("Coupon introuvable.")
        old_value = self._audit_value(coupon)
        used = await self._coupon_repository.exists_orders(coupon.id)
        if used:
            coupon.is_active = False
        else:
            await self._coupon_repository.delete(coupon)
        await self._admin_repository.add_audit_log(
            actor_id,
            AdminAuditAction.COUPON_DELETED,
            coupon.id,
            ip,
            target_key=coupon.code,
            old_value=old_value,
            new_value={"deactivated": used},
        )
        await self._coupon_repository.commit()

    async def _validate_ebook(self, ebook_id: UUID | None) -> str | None:
        if ebook_id is None:
            return None
        ebook = await self._ebook_repository.get_by_id(ebook_id)
        if ebook is None:
            raise NotFoundError("Ebook introuvable.")
        return ebook.title

    async def _ebook_title(self, ebook_id: UUID | None) -> str | None:
        if ebook_id is None:
            return None
        ebook = await self._ebook_repository.get_by_id(ebook_id)
        return ebook.title if ebook is not None else None

    def _validate_fields(
        self,
        coupon_type: CouponType,
        value: int,
        starts_at: datetime | None,
        expires_at: datetime | None,
    ) -> None:
        if coupon_type is CouponType.PERCENT:
            if value < 1 or value > 100:
                raise BadRequestError("Le pourcentage doit être compris entre 1 et 100.")
        elif value <= 0:
            raise BadRequestError("La réduction fixe doit être positive.")
        start = to_utc(starts_at)
        end = to_utc(expires_at)
        if start is not None and end is not None and start >= end:
            raise BadRequestError("La date de fin doit être postérieure à la date de début.")

    def _audit_value(self, coupon: Coupon) -> dict[str, Any]:
        return {
            "code": coupon.code,
            "type": coupon.type.value,
            "value": coupon.value,
            "ebook_id": str(coupon.ebook_id) if coupon.ebook_id is not None else None,
            "max_uses": coupon.max_uses,
            "starts_at": coupon.starts_at.isoformat() if coupon.starts_at is not None else None,
            "expires_at": coupon.expires_at.isoformat() if coupon.expires_at is not None else None,
            "is_active": coupon.is_active,
        }

    def _read(
        self,
        coupon: Coupon,
        ebook_title: str | None,
        uses_count: int,
    ) -> CouponRead:
        return CouponRead(
            id=coupon.id,
            code=normalize_coupon_code(coupon.code),
            type=coupon.type,
            value=coupon.value,
            ebook_id=coupon.ebook_id,
            ebook_title=ebook_title,
            max_uses=coupon.max_uses,
            uses_count=uses_count,
            starts_at=coupon.starts_at,
            expires_at=coupon.expires_at,
            is_active=coupon.is_active,
            created_at=coupon.created_at,
        )
