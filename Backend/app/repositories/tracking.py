import hashlib
import json
import secrets
from collections.abc import Awaitable
from datetime import date
from typing import Any, cast

from redis.asyncio import Redis

TRACKING_QUEUE_KEY = "stats:pageviews:queue"
VISITOR_SALT_KEY_PREFIX = "stats:visitor_salt"
VISITOR_SALT_TTL_SECONDS = 2 * 24 * 3600
TRACKING_RATE_LIMIT_KEY_PREFIX = "stats:pageview:rate"


class TrackingRepository:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def hit_rate_limit(self, ip: str, window_seconds: int) -> int:
        digest = hashlib.sha256(ip.encode("utf-8")).hexdigest()
        key = f"{TRACKING_RATE_LIMIT_KEY_PREFIX}:{digest}"
        count = int(await self._redis.incr(key))
        if count == 1:
            await self._redis.expire(key, window_seconds)
        return count

    async def daily_salt(self, day: date) -> str:
        key = f"{VISITOR_SALT_KEY_PREFIX}:{day.isoformat()}"
        existing = await self._redis.get(key)
        if existing is not None:
            return str(existing)
        candidate = secrets.token_hex(32)
        created = await cast(
            Awaitable[Any],
            self._redis.set(
                key,
                candidate,
                nx=True,
                ex=VISITOR_SALT_TTL_SECONDS,
            ),
        )
        if created:
            return candidate
        stored = await self._redis.get(key)
        return str(stored) if stored is not None else candidate

    async def enqueue(self, event: dict[str, object]) -> None:
        await cast(
            Awaitable[Any],
            self._redis.rpush(TRACKING_QUEUE_KEY, json.dumps(event)),
        )

    async def dequeue_batch(self, size: int) -> list[str]:
        items = await cast(
            Awaitable[list[str]],
            self._redis.lrange(TRACKING_QUEUE_KEY, 0, size - 1),
        )
        return list(items)

    async def trim(self, size: int) -> None:
        await cast(
            Awaitable[Any],
            self._redis.ltrim(TRACKING_QUEUE_KEY, size, -1),
        )
