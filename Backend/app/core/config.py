from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

WEAK_SECRET_KEYS = {
    "change-me",
    "changeme",
    "change-me-in-production",
    "change-me-in-production-please-use-32-chars-min",
    "secret",
    "secret-key",
    "development-secret-key",
    "test-secret-key-with-at-least-32-characters",
    "your-secret-key",
    "your-secret-key-with-at-least-32-characters",
}
PRODUCTION_REQUIRED_FIELDS = (
    "SMTP_HOST",
    "SMTP_USERNAME",
    "SMTP_PASSWORD",
)
R2_REQUIRED_FIELDS = (
    "R2_ACCOUNT_ID",
    "R2_ACCESS_KEY_ID",
    "R2_SECRET_ACCESS_KEY",
    "R2_BUCKET",
    "R2_PUBLIC_BASE_URL",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", Path(".env")),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "Prebook API"
    ENV: Literal["local", "development", "staging", "production", "test"] = "local"
    DEBUG: bool = False
    DOCS_ENABLED: bool = True
    SECRET_KEY: str = Field(min_length=32)
    DATABASE_URL: str
    REDIS_URL: str
    CORS_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://localhost:5174",
        ]
    )
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = Field(default=10, ge=1)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0)
    DB_POOL_RECYCLE_SECONDS: int = Field(default=1800, ge=0)
    DB_POOL_TIMEOUT_SECONDS: float = Field(default=30.0, gt=0)
    DB_STATEMENT_TIMEOUT_MS: int = Field(default=10000, ge=100)
    REDIS_MAX_CONNECTIONS: int = Field(default=50, ge=1)
    REDIS_SOCKET_TIMEOUT_SECONDS: float = Field(default=5.0, gt=0)
    REQUEST_MAX_BYTES: int = Field(default=60 * 1024 * 1024, ge=1024)
    HTTP_TIMEOUT_SECONDS: float = Field(default=15.0, gt=0)
    SECURITY_HSTS_SECONDS: int = Field(default=31536000, ge=0)
    SENTRY_DSN: str | None = None
    SENTRY_TRACES_SAMPLE_RATE: float = Field(default=0.0, ge=0.0, le=1.0)
    ACCESS_TOKEN_TTL_MINUTES: int = Field(default=15, ge=1)
    REFRESH_TOKEN_TTL_DAYS: int = Field(default=7, ge=1)
    LOGIN_RATE_LIMIT_ATTEMPTS: int = Field(default=5, ge=1)
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)
    REVIEW_RATE_LIMIT_ATTEMPTS: int = Field(default=3, ge=1)
    REVIEW_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=3600, ge=1)
    PASSWORD_MIN_LENGTH: int = Field(default=8, ge=8)
    STORAGE_ROOT: Path = Path("storage")
    STORAGE_PUBLIC_URL: str = "/media"
    STORAGE_BACKEND: Literal["local", "r2"] = "local"
    MAX_PDF_UPLOAD_BYTES: int = Field(default=50 * 1024 * 1024, ge=1)
    MAX_COVER_UPLOAD_BYTES: int = Field(default=5 * 1024 * 1024, ge=1)
    R2_ACCOUNT_ID: str | None = None
    R2_ACCESS_KEY_ID: str | None = None
    R2_SECRET_ACCESS_KEY: str | None = None
    R2_BUCKET: str | None = None
    R2_PUBLIC_BASE_URL: str | None = None
    PRESIGNED_URL_TTL_SECONDS: int = Field(default=300, ge=1)
    CLOUDFLARE_ACCOUNT_ID: str | None = None
    CLOUDFLARE_STREAM_API_TOKEN: str | None = None
    CLOUDFLARE_STREAM_WEBHOOK_SECRET: str | None = None
    VIDEO_MAX_DURATION_SECONDS: int = Field(default=600, ge=1)
    VIDEO_MAX_SIZE_BYTES: int = Field(default=500 * 1024 * 1024, ge=1)
    ORDER_RATE_LIMIT_ATTEMPTS: int = Field(default=10, ge=1)
    ORDER_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)
    COUPON_VALIDATE_RATE_LIMIT_ATTEMPTS: int = Field(default=10, ge=1)
    COUPON_VALIDATE_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)
    ORDER_PAYMENT_LINK_MINUTES: int = Field(default=30, ge=1)
    ORDER_RECONCILIATION_MAX_AGE_MINUTES: int = Field(default=120, ge=1)
    ORDER_RECONCILIATION_INTERVAL_MINUTES: int = Field(default=2, ge=1)
    ORDER_RECONCILIATION_MAX_INTERVAL_MINUTES: int = Field(default=30, ge=1)
    ORDER_TASK_BATCH_SIZE: int = Field(default=100, ge=1)
    PAYMENT_PROVIDER: Literal["moneyfusion", "ipay_money", "fake"] = "moneyfusion"
    PAYMENT_FAKE_ENABLED: bool = True
    PAYMENT_FAKE_WEBHOOK_SECRET: str = "fake-webhook-secret"
    MONEYFUSION_API_URL: str | None = None
    MONEYFUSION_STATUS_BASE_URL: str = "https://pay.moneyfusion.net"
    MONEYFUSION_WEBHOOK_PATH_SECRET: str | None = None
    MONEYFUSION_WEBHOOK_RATE_LIMIT_ATTEMPTS: int = Field(default=600, ge=1)
    MONEYFUSION_WEBHOOK_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)
    MONEYFUSION_ORDER_TTL_MINUTES: int = Field(default=30, ge=1)
    FRONTEND_BASE_URL: str = "https://prebook.example"
    API_PUBLIC_BASE_URL: str = "http://localhost:8000"
    DOWNLOAD_URL_BASE: str | None = None
    DOWNLOAD_TOKEN_TTL_DAYS: int = Field(default=7, ge=1)
    DOWNLOAD_MAX_DOWNLOADS: int = Field(default=5, ge=1)
    DOWNLOAD_RESEND_RATE_LIMIT_ATTEMPTS: int = Field(default=3, ge=1)
    DOWNLOAD_RESEND_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=3600, ge=1)
    DOWNLOAD_RATE_LIMIT_ATTEMPTS: int = Field(default=30, ge=1)
    DOWNLOAD_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)
    WATERMARK_MAX_SOURCE_BYTES: int = Field(default=50 * 1024 * 1024, ge=1)
    WATERMARK_MAX_TRACE_BYTES: int = Field(default=20 * 1024 * 1024, ge=1)
    SMTP_HOST: str | None = None
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USERNAME: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM: str = "Amoumoune LN <no-reply@prebook.example>"
    SMTP_STARTTLS: bool = True
    SMTP_SSL: bool = False
    SMTP_TIMEOUT_SECONDS: int = Field(default=30, ge=1)
    IPAY_SECRET_KEY: str | None = None
    IPAY_ENVIRONMENT: Literal["sandbox", "live"] = "sandbox"
    IPAY_WEBHOOK_SECRET: str | None = None
    IPAY_BASE_URL: str = "https://i-pay.money/api/v1"
    STATS_TIMEZONE: str = "Africa/Niamey"
    STATS_CACHE_TTL_SECONDS: int = Field(default=60, ge=1)
    STATS_PAGEVIEW_RETENTION_DAYS: int = Field(default=90, ge=1)
    STATS_MAX_RANGE_DAYS: int = Field(default=366, ge=1)
    STATS_EXPORT_BATCH_SIZE: int = Field(default=500, ge=1)
    TRACK_RATE_LIMIT_ATTEMPTS: int = Field(default=120, ge=1)
    TRACK_RATE_LIMIT_WINDOW_SECONDS: int = Field(default=60, ge=1)

    @property
    def is_production(self) -> bool:
        return self.ENV == "production"

    @property
    def docs_enabled(self) -> bool:
        return self.DOCS_ENABLED and not self.is_production

    @property
    def fake_payments_enabled(self) -> bool:
        return self.PAYMENT_FAKE_ENABLED and self.ENV != "production"

    @property
    def download_base_url(self) -> str:
        base = self.DOWNLOAD_URL_BASE or f"{self.FRONTEND_BASE_URL.rstrip('/')}/api/v1"
        return base.rstrip("/")

    @property
    def storage_private_dir(self) -> Path:
        return (self.STORAGE_ROOT / "private").resolve()

    @property
    def storage_public_dir(self) -> Path:
        return (self.STORAGE_ROOT / "public").resolve()

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def split_cors_origins(cls, value: object) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped == "*":
                return ["*"]
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        if isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
            return [str(origin) for origin in value]
        raise ValueError("CORS_ORIGINS doit être une chaîne ou une séquence")

    @field_validator("CORS_ORIGINS")
    @classmethod
    def validate_cors_origins(cls, value: list[str]) -> list[str]:
        for origin in value:
            if origin == "*":
                continue
            if not origin.startswith(("http://", "https://")):
                raise ValueError(f"Origine CORS invalide : {origin}")
            if origin.endswith("/"):
                raise ValueError(f"Origine CORS sans slash final attendue : {origin}")
        return value

    @model_validator(mode="after")
    def validate_production(self) -> "Settings":
        if not self.is_production:
            return self
        if self.DEBUG:
            raise ValueError("DEBUG doit être désactivé en production.")
        if self._is_weak_secret(self.SECRET_KEY):
            raise ValueError(
                "SECRET_KEY est faible ou par défaut, refusez de démarrer en production."
            )
        if "*" in self.CORS_ORIGINS:
            raise ValueError("CORS_ORIGINS ne peut pas contenir '*' en production.")
        if not self.CORS_ORIGINS:
            raise ValueError("CORS_ORIGINS doit lister au moins une origine en production.")
        if self.PAYMENT_FAKE_ENABLED:
            raise ValueError("PAYMENT_FAKE_ENABLED doit être désactivé en production.")
        if self.PAYMENT_PROVIDER == "fake":
            raise ValueError("PAYMENT_PROVIDER=fake est interdit en production.")
        if not self.FRONTEND_BASE_URL.startswith("https://"):
            raise ValueError("FRONTEND_BASE_URL doit utiliser HTTPS en production.")
        missing = [name for name in PRODUCTION_REQUIRED_FIELDS if not getattr(self, name)]
        if self.PAYMENT_PROVIDER == "moneyfusion":
            if not self.MONEYFUSION_API_URL:
                missing.append("MONEYFUSION_API_URL")
            elif not self.MONEYFUSION_API_URL.startswith("https://"):
                raise ValueError("MONEYFUSION_API_URL doit utiliser HTTPS en production.")
            if not self.MONEYFUSION_WEBHOOK_PATH_SECRET:
                missing.append("MONEYFUSION_WEBHOOK_PATH_SECRET")
            if not self.MONEYFUSION_STATUS_BASE_URL.startswith("https://"):
                raise ValueError("MONEYFUSION_STATUS_BASE_URL doit utiliser HTTPS en production.")
            if not self.API_PUBLIC_BASE_URL.startswith("https://"):
                raise ValueError("API_PUBLIC_BASE_URL doit utiliser HTTPS en production.")
        elif self.PAYMENT_PROVIDER == "ipay_money":
            missing.extend(
                name
                for name in ("IPAY_SECRET_KEY", "IPAY_WEBHOOK_SECRET")
                if not getattr(self, name)
            )
        if self.STORAGE_BACKEND == "r2":
            missing.extend(name for name in R2_REQUIRED_FIELDS if not getattr(self, name))
        if missing:
            raise ValueError(
                "Variables obligatoires manquantes en production : " + ", ".join(missing)
            )
        return self

    @staticmethod
    def _is_weak_secret(value: str) -> bool:
        normalized = value.strip().lower()
        if normalized in WEAK_SECRET_KEYS:
            return True
        if normalized.startswith(("change-me", "changeme", "test-", "dev-", "your-")):
            return True
        return len(set(normalized)) < 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
