import json
import logging
from uuid import UUID

import redis.asyncio as aioredis

from .config import settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None

CACHE_TTL = 300  # 5 minutes


def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )
    return _redis_client


async def get_cached(key: str) -> dict | None:
    """Get a cached value. Returns None on miss."""
    r = get_redis()
    data = await r.get(key)
    if data:
        logger.info(f"[Redis HIT] {key}")
        return json.loads(data)
    logger.info(f"[Redis MISS] {key}")
    return None


async def set_cached(key: str, value: dict, ttl: int = CACHE_TTL) -> None:
    """Cache a value with TTL."""
    r = get_redis()
    await r.set(key, json.dumps(value, default=str), ex=ttl)
    logger.info(f"[Redis SET] {key} (TTL={ttl}s)")


async def invalidate(key: str) -> None:
    """Delete a cached key."""
    r = get_redis()
    deleted = await r.delete(key)
    if deleted:
        logger.info(f"[Redis INVALIDATE] {key}")
    else:
        logger.info(f"[Redis INVALIDATE] {key} (key not found, no-op)")


async def invalidate_pattern(pattern: str) -> None:
    """Delete all keys matching a pattern."""
    r = get_redis()
    keys = []
    async for key in r.scan_iter(match=pattern):
        keys.append(key)
    if keys:
        await r.delete(*keys)
        logger.info(f"[Redis INVALIDATE_PATTERN] {pattern} — deleted {len(keys)} keys")
    else:
        logger.info(f"[Redis INVALIDATE_PATTERN] {pattern} — no keys matched")
