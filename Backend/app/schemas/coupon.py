from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.enums import CouponType


def normalize_coupon_code(value: str) -> str:
    return value.strip().upper()


def _normalize_datetime(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class CouponCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=64)
    type: CouponType
    value: int = Field(ge=1)
    ebook_id: UUID | None = None
    max_uses: int | None = Field(default=None, ge=1)
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        cleaned = normalize_coupon_code(value)
        if not cleaned:
            raise ValueError("Code promo obligatoire.")
        return cleaned

    @model_validator(mode="after")
    def validate_value(self) -> "CouponCreate":
        if self.type is CouponType.PERCENT and self.value > 100:
            raise ValueError("Le pourcentage doit être compris entre 1 et 100.")
        starts_at = _normalize_datetime(self.starts_at)
        expires_at = _normalize_datetime(self.expires_at)
        if starts_at is not None and expires_at is not None and starts_at >= expires_at:
            raise ValueError("La date de fin doit être postérieure à la date de début.")
        return self


class CouponUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str | None = Field(default=None, min_length=1, max_length=64)
    type: CouponType | None = None
    value: int | None = Field(default=None, ge=1)
    ebook_id: UUID | None = None
    max_uses: int | None = Field(default=None, ge=1)
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = normalize_coupon_code(value)
        if not cleaned:
            raise ValueError("Code promo obligatoire.")
        return cleaned

    @model_validator(mode="after")
    def check_update(self) -> "CouponUpdate":
        if not self.model_fields_set:
            raise ValueError("Aucune modification fournie.")
        return self


class CouponRead(BaseModel):
    id: UUID
    code: str
    type: CouponType
    value: int
    ebook_id: UUID | None
    ebook_title: str | None = None
    max_uses: int | None
    uses_count: int = 0
    starts_at: datetime | None
    expires_at: datetime | None
    is_active: bool
    created_at: datetime


class CouponListResponse(BaseModel):
    items: list[CouponRead]
    total: int
    page: int
    page_size: int
    pages: int


class CouponValidateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    ebook_slug: str = Field(min_length=1, max_length=255)
    code: str = Field(min_length=1, max_length=64)

    @field_validator("ebook_slug")
    @classmethod
    def strip_slug(cls, value: str) -> str:
        return value.strip()

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        cleaned = normalize_coupon_code(value)
        if not cleaned:
            raise ValueError("Code promo obligatoire.")
        return cleaned


class CouponValidationResponse(BaseModel):
    code: str
    original: int
    discount: int
    total: int
    original_amount: int
    discount_amount: int
    currency: str = "XOF"
