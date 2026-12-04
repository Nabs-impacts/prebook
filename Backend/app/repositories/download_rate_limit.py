import hashlib
from uuid import UUID

from redis.asyncio import Redis

DOWNLOAD_RESEND_KEY_PREFIX = "downloads:resend"
DOWNLOAD_REQUEST_KEY_PREFIX = "downloads:request"


class DownloadRateLimitRepository:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def hit_ip(self, ip: str, window_seconds: int) -> int:
        digest = hashlib.sha256(ip.encode("utf-8")).hexdigest()
        return await self._hit(f"{DOWNLOAD_RESEND_KEY_PREFIX}:ip:{digest}", window_seconds)

    async def hit_download_ip(self, ip: str, window_seconds: int) -> int:
        digest = hashlib.sha256(ip.encode("utf-8")).hexdigest()
        return await self._hit(f"{DOWNLOAD_REQUEST_KEY_PREFIX}:ip:{digest}", window_seconds)

    async def hit_order(self, order_id: UUID, window_seconds: int) -> int:
        return await self._hit(f"{DOWNLOAD_RESEND_KEY_PREFIX}:order:{order_id}", window_seconds)

    async def _hit(self, key: str, window_seconds: int) -> int:
        count = int(await self._redis.incr(key))
        if count == 1:
            await self._redis.expire(key, window_seconds)
        return count
