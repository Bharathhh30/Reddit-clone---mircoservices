from src.database import SessionLocal
from src.repositories.refresh_token import RefreshTokenRepository


async def run_refresh_token_cleanup_job():
    async with SessionLocal() as db:
        repo = RefreshTokenRepository(db)
        await repo.delete_all_expired_tokens()
