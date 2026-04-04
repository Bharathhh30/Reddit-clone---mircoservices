import logging

import redis.asyncio as aioredis

from .config import settings

logger = logging.getLogger(__name__)

redis_client: aioredis.Redis = aioredis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
)

IDEMPOTENCY_TTL = 60 * 60 * 24 * 7  # 7 days


async def is_processed(event_id: str) -> bool:
    """Return True if this event_id has already been handled."""
    key = f"platform:processed:{event_id}"
    result = await redis_client.exists(key) == 1
    if result:
        logger.info(f"[Redis HIT] idempotency key exists: {key}")
    else:
        logger.info(f"[Redis MISS] idempotency key not found: {key}")
    return result


async def mark_processed(event_id: str) -> None:
    """Mark event_id as handled. Call AFTER successful DB write."""
    key = f"platform:processed:{event_id}"
    await redis_client.set(key, "1", ex=IDEMPOTENCY_TTL)
    logger.info(f"[Redis SET] idempotency key stored: {key} (TTL={IDEMPOTENCY_TTL}s)")
