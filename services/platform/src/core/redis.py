import redis.asyncio as aioredis

from .config import settings

redis_client: aioredis.Redis = aioredis.from_url(
    settings.REDIS_URL,
    decode_responses=True,
)

IDEMPOTENCY_TTL = 60 * 60 * 24 * 7  # 7 days


async def is_processed(event_id: str) -> bool:
    """Return True if this event_id has already been handled."""
    return await redis_client.exists(f"platform:processed:{event_id}") == 1


async def mark_processed(event_id: str) -> None:
    """Mark event_id as handled. Call AFTER successful DB write."""
    await redis_client.set(
        f"platform:processed:{event_id}", "1", ex=IDEMPOTENCY_TTL
    )
