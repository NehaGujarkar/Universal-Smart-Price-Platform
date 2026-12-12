import json
import logging
import time
from typing import Any

from redis.asyncio import Redis

from app.core.config import settings

logger = logging.getLogger(__name__)


class CacheService:
    """Async Redis cache with graceful in-memory TTL fallback for local dev without Redis."""

    def __init__(self) -> None:
        self._redis: Redis | None = None
        self._memory_store: dict[str, tuple[float, str]] = {}

    async def connect(self) -> None:
        try:
            client = Redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)
            await client.ping()
            self._redis = client
            logger.info("Connected to Redis cache at %s", settings.REDIS_URL)
        except Exception as exc:
            self._redis = None
            logger.warning("Redis unavailable (%s); using in-memory TTL cache fallback.", exc)

    async def close(self) -> None:
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None

    async def get_json(self, key: str) -> Any | None:
        if self._redis is not None:
            try:
                raw = await self._redis.get(key)
                return json.loads(raw) if raw else None
            except Exception as exc:
                logger.warning("Redis get failed for %s: %s", key, exc)

        entry = self._memory_store.get(key)
        if not entry:
            return None
        expires_at, raw = entry
        if time.time() > expires_at:
            self._memory_store.pop(key, None)
            return None
        return json.loads(raw)

    async def set_json(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        ttl = ttl_seconds or settings.CACHE_TTL_SECONDS
        serialized = json.dumps(value, default=str)
        if self._redis is not None:
            try:
                await self._redis.set(key, serialized, ex=ttl)
                return
            except Exception as exc:
                logger.warning("Redis set failed for %s: %s", key, exc)

        self._memory_store[key] = (time.time() + ttl, serialized)

    async def delete(self, key: str) -> None:
        if self._redis is not None:
            try:
                await self._redis.delete(key)
            except Exception:
                pass
        self._memory_store.pop(key, None)


cache = CacheService()
