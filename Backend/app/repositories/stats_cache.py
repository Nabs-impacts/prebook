import json
from typing import Any

from redis.asyncio import Redis

STATS_CACHE_KEY_PREFIX = "stats:cache"


class StatsCacheRepository:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def get(self, key: str) -> dict[str, Any] | None:
        raw = await self._redis.get(f"{STATS_CACHE_KEY_PREFIX}:{key}")
        if raw is None:
            return None
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not isinstance(payload, dict):
            return None
        return payload

    async def set(self, key: str, payload: dict[str, Any], ttl_seconds: int) -> None:
        await self._redis.set(
            f"{STATS_CACHE_KEY_PREFIX}:{key}",
            json.dumps(payload),
            ex=ttl_seconds,
        )
