import hashlib

from redis.asyncio import Redis

ORDER_RATE_LIMIT_KEY_PREFIX = "orders:rate"


class OrderRateLimitRepository:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    def _key(self, ip: str, prefix: str = ORDER_RATE_LIMIT_KEY_PREFIX) -> str:
        digest = hashlib.sha256(ip.encode("utf-8")).hexdigest()
        return f"{prefix}:{digest}"

    async def _hit(self, key: str, window_seconds: int) -> int:
        count = int(await self._redis.incr(key))
        if count == 1:
            await self._redis.expire(key, window_seconds)
        return count

    async def hit(self, ip: str, window_seconds: int) -> int:
        return await self._hit(self._key(ip), window_seconds)

    async def hit_webhook(self, ip: str, window_seconds: int) -> int:
        return await self._hit(
            self._key(ip, "orders:webhook:rate"),
            window_seconds,
        )
