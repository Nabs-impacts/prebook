from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DownloadResendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_public_id: UUID
    email: EmailStr


class GenericMessageResponse(BaseModel):
    message: str = Field(
        default="Si ces informations correspondent à une commande, un email a été envoyé."
    )


class AdminDownloadTokenRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    expires_at: datetime
    max_downloads: int
    download_count: int
    revoked_at: datetime | None
    created_at: datetime


class AdminDownloadEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    token_id: UUID
    order_id: UUID
    ip_hash: str | None
    user_agent: str | None
    created_at: datetime


class AdminOrderDownloadsResponse(BaseModel):
    tokens: list[AdminDownloadTokenRead]
    events: list[AdminDownloadEventRead]


class WatermarkTraceResponse(BaseModel):
    found: bool
    watermark_id: str | None
    order_id: UUID | None
    buyer_name: str | None
    buyer_email: str | None
    ebook_title: str | None
    ordered_at: datetime | None
