

from fastapi import HTTPException

from src.core.redis import redis_client

async def check_login_rate_limit(ip: str) -> None:
    count = await redis_client.incr(f"login_attempt:{ip}")
    if count == 1:
        await redis_client.expire(f"login_attempt:{ip}", 900)
    
    if count > 5:
        raise HTTPException(status_code=429, detail="Too many requests")