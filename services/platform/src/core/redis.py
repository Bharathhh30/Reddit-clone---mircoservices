import logging

import redis.asyncio as aioredis

from .config import settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None

IDEMPOTENCY_TTL = 60 * 60 * 24 * 7  # 7 days


def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )
    return _redis_client


async def is_token_blacklisted(token: str) -> bool:
    r = get_redis()
    return await r.exists(f"blacklist:{token}") == 1


async def is_processed(event_id: str) -> bool:
    """Return True if this event_id has already been handled."""
    r = get_redis()
    key = f"platform:processed:{event_id}"
    result = await r.exists(key) == 1
    if result:
        logger.info(f"[Redis HIT] idempotency key exists: {key}")
    else:
        logger.info(f"[Redis MISS] idempotency key not found: {key}")
    return result


async def mark_processed(event_id: str) -> None:
    """Mark event_id as handled. Call AFTER successful DB write."""
    r = get_redis()
    key = f"platform:processed:{event_id}"
    await r.set(key, "1", ex=IDEMPOTENCY_TTL)
    logger.info(f"[Redis SET] idempotency key stored: {key} (TTL={IDEMPOTENCY_TTL}s)")
