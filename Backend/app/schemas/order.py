import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import FulfillmentStatus, OrderStatus

PHONE_SEPARATORS_PATTERN = re.compile(r"[\s.\-()]+")


def normalize_niger_phone(value: str) -> str:
    compact = PHONE_SEPARATORS_PATTERN.sub("", value.strip())
    if compact.startswith("+227"):
        digits = compact[4:]
    elif compact.startswith("00227"):
        digits = compact[5:]
    elif compact.startswith("227") and len(compact) == 11:
        digits = compact[3:]
    else:
        digits = compact
    if not digits.isdigit() or len(digits) != 8:
        raise ValueError("Numéro de téléphone invalide : format attendu +227 suivi de 8 chiffres.")
    return f"+227{digits}"


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    ebook_slug: str = Field(min_length=1, max_length=255)
    buyer_name: str = Field(min_length=1, max_length=255)
    buyer_email: EmailStr
    buyer_phone: str | None = Field(default=None, min_length=8, max_length=24)
    coupon_code: str | None = Field(default=None, min_length=1, max_length=64)
    payment_method: str | None = Field(default=None, max_length=50)

    @field_validator("ebook_slug", "buyer_name")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("buyer_phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_niger_phone(value)

    @field_validator("coupon_code")
    @classmethod
    def clean_coupon_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Code promo invalide.")
        return cleaned


class OrderCreateResponse(BaseModel):
    public_id: UUID | None
    status: OrderStatus
    amount: int
    original_amount: int = 0
    discount_amount: int = 0
    coupon_code: str | None = None
    currency: str
    provider: str
    payment_url: str | None
    payment_expires_at: datetime | None
    created_at: datetime
    delivery_email: str | None = None
    claim_token: str | None = None


class OrderStatusResponse(BaseModel):
    public_id: UUID
    status: OrderStatus
    amount: int
    original_amount: int = 0
    discount_amount: int = 0
    currency: str
    provider: str = ""
    payment_url: str | None
    payment_expires_at: datetime | None
    created_at: datetime
    paid_at: datetime | None
    fulfillment_status: FulfillmentStatus


class OrderClaimRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    token: str = Field(min_length=10, max_length=200)


class OrderClaimResponse(BaseModel):
    download_url: str


class AdminOrderRead(BaseModel):
    id: UUID
    buyer_name: str
    buyer_email: str
    ebook_id: UUID
    ebook_title: str
    ebook_slug: str
    amount: int
    original_amount: int = 0
    discount_amount: int = 0
    coupon_code: str | None = None
    currency: str
    status: OrderStatus
    provider: str
    provider_reference: str | None
    payment_url: str | None
    payment_expires_at: datetime | None
    payment_failure_reason: str | None
    payment_method_used: str | None = None
    net_amount: int | None = None
    paid_at: datetime | None
    created_at: datetime
    fulfillment_status: FulfillmentStatus


class AdminOrderListResponse(BaseModel):
    items: list[AdminOrderRead]
    total: int
    page: int
    page_size: int
    pages: int
