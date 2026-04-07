import redis.asyncio as aioredis

from .config import settings

_redis_client: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
        )
    return _redis_client


async def blacklist_token(token: str, expires_in_seconds: int) -> None:
    """Store the token in Redis with a TTL matching the remaining token lifetime."""
    if expires_in_seconds > 0:
        r = get_redis()
        await r.setex(f"blacklist:{token}", expires_in_seconds, "1")


async def is_token_blacklisted(token: str) -> bool:
    r = get_redis()
    return await r.exists(f"blacklist:{token}") == 1
