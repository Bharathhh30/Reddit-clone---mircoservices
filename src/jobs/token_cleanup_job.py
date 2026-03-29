

from src.repositories.email_token import EmailTokenRepository

from src.database import SessionLocal


async def run_token_cleanup_job():
    async with SessionLocal() as db:
        repo = EmailTokenRepository(db)
        await repo.delete_existing_tokens()