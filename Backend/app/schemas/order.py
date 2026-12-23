import re
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import OrderStatus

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
    buyer_phone: str = Field(min_length=8, max_length=24)
    payment_method: str | None = Field(default=None, max_length=50)

    @field_validator("ebook_slug", "buyer_name")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("buyer_phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_niger_phone(value)


class OrderCreateResponse(BaseModel):
    public_id: UUID
    status: OrderStatus
    amount: int
    currency: str
    provider: str
    payment_url: str | None
    payment_expires_at: datetime | None
    created_at: datetime


class OrderStatusResponse(BaseModel):
    public_id: UUID
    status: OrderStatus
    amount: int
    currency: str
    payment_url: str | None
    payment_expires_at: datetime | None
    created_at: datetime
    paid_at: datetime | None


class AdminOrderRead(BaseModel):
    id: UUID
    buyer_name: str
    buyer_email: str
    ebook_id: UUID
    ebook_title: str
    ebook_slug: str
    amount: int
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


class AdminOrderListResponse(BaseModel):
    items: list[AdminOrderRead]
    total: int
    page: int
    page_size: int
    pages: int
