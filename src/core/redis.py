
import redis.asyncio as aioredis
from src.core.config import settings

redis_client = aioredis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
)


async def blacklist_token(token, expires_in_seconds):
    if expires_in_seconds > 0:
        await redis_client.setex(f"blacklist:{token}", expires_in_seconds, "1")

async def is_token_blacklisted(token):
    return await redis_client.exists(f"blacklist:{token}") == 1

