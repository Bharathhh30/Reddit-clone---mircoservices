import json
import logging
from uuid import UUID

import redis.asyncio as aioredis

from .config import settings

logger = logging.getLogger(__name__)

redis_client: aioredis.Redis = aioredis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
)

CACHE_TTL = 300  # 5 minutes


async def get_cached(key: str) -> dict | None:
    """Get a cached value. Returns None on miss."""
    data = await redis_client.get(key)
    if data:
        logger.info(f"[Redis HIT] {key}")
        return json.loads(data)
    logger.info(f"[Redis MISS] {key}")
    return None


async def set_cached(key: str, value: dict, ttl: int = CACHE_TTL) -> None:
    """Cache a value with TTL."""
    await redis_client.set(key, json.dumps(value, default=str), ex=ttl)
    logger.info(f"[Redis SET] {key} (TTL={ttl}s)")


async def invalidate(key: str) -> None:
    """Delete a cached key."""
    deleted = await redis_client.delete(key)
    if deleted:
        logger.info(f"[Redis INVALIDATE] {key}")
    else:
        logger.info(f"[Redis INVALIDATE] {key} (key not found, no-op)")


async def invalidate_pattern(pattern: str) -> None:
    """Delete all keys matching a pattern."""
    keys = []
    async for key in redis_client.scan_iter(match=pattern):
        keys.append(key)
    if keys:
        await redis_client.delete(*keys)
        logger.info(f"[Redis INVALIDATE_PATTERN] {pattern} — deleted {len(keys)} keys")
    else:
        logger.info(f"[Redis INVALIDATE_PATTERN] {pattern} — no keys matched")
