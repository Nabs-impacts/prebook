import hashlib
import hmac
import logging
import re
from datetime import datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from app.repositories.tracking import TrackingRepository
from app.schemas.tracking import PageViewCreate

logger = logging.getLogger("prebook.tracking")

BOT_PATTERNS = (
    "bot",
    "crawl",
    "spider",
    "slurp",
    "bingpreview",
    "facebookexternalhit",
    "headlesschrome",
    "python-requests",
    "python-httpx",
    "curl/",
    "wget",
    "scrapy",
    "httpclient",
    "uptime",
    "pingdom",
    "lighthouse",
    "pagespeed",
)

UUID_SEGMENT = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
LONG_HEX_SEGMENT = re.compile(r"^[0-9a-fA-F]{24,}$")
NUMERIC_SEGMENT = re.compile(r"^\d+$")


def is_bot(user_agent: str | None) -> bool:
    if user_agent is None:
        return True
    normalized = user_agent.strip().lower()
    if not normalized:
        return True
    return any(pattern in normalized for pattern in BOT_PATTERNS)


def normalize_path(path: str) -> str:
    raw = path.split("?", 1)[0].split("#", 1)[0]
    segments = [segment for segment in raw.split("/") if segment]
    normalized_segments: list[str] = []
    for segment in segments:
        if (
            UUID_SEGMENT.match(segment)
            or LONG_HEX_SEGMENT.match(segment)
            or NUMERIC_SEGMENT.match(segment)
        ):
            normalized_segments.append(":id")
        else:
            normalized_segments.append(segment)
    normalized = "/" + "/".join(normalized_segments)
    return normalized[:2048]


def normalize_referrer(referrer: str | None) -> str | None:
    if referrer is None:
        return None
    candidate = referrer.strip()
    if not candidate:
        return None
    if "://" not in candidate:
        candidate = f"//{candidate}"
    try:
        parsed = urlsplit(candidate)
    except ValueError:
        return None
    host = parsed.hostname
    if not host:
        return None
    normalized = host.lower()
    if normalized.startswith("www."):
        normalized = normalized[4:]
    return normalized[:255] or None


def visitor_hash(salt: str, ip: str, user_agent: str) -> str:
    message = f"{ip}|{user_agent}".encode()
    return hmac.new(salt.encode("utf-8"), message, hashlib.sha256).hexdigest()


class TrackingService:
    def __init__(
        self,
        repository: TrackingRepository,
        *,
        timezone: ZoneInfo,
        rate_limit_attempts: int,
        rate_limit_window_seconds: int,
    ) -> None:
        self._repository = repository
        self._timezone = timezone
        self._rate_limit_attempts = rate_limit_attempts
        self._rate_limit_window_seconds = rate_limit_window_seconds

    async def record(
        self,
        payload: PageViewCreate,
        ip: str,
        user_agent: str | None,
    ) -> bool:
        try:
            if is_bot(user_agent):
                return False
            normalized_path = normalize_path(payload.path)
            if not normalized_path.startswith("/"):
                return False
            attempts = await self._repository.hit_rate_limit(
                ip,
                self._rate_limit_window_seconds,
            )
            if attempts > self._rate_limit_attempts:
                return False
            now = datetime.now(self._timezone)
            salt = await self._repository.daily_salt(now.date())
            digest = visitor_hash(salt, ip, user_agent or "")
            await self._repository.enqueue(
                {
                    "path": normalized_path,
                    "referrer": normalize_referrer(payload.referrer),
                    "visitor_hash": digest,
                    "created_at": now.isoformat(),
                }
            )
            return True
        except Exception as error:
            logger.warning(
                "pageview_tracking_skipped",
                extra={"extra_fields": {"error": type(error).__name__}},
            )
            return False
