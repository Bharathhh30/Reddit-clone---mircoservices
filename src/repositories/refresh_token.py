from src.models.refresh_token import RefreshToken
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone

class RefreshTokenRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_token(self, user_id: str, token: str, expires_at: datetime) -> RefreshToken:
        new_token = RefreshToken(
            user_id=user_id,
            token=token,
            expires_at=expires_at
        )
        self.db.add(new_token)
        await self.db.commit()
        return new_token

    async def get_token(self, token: str) -> RefreshToken | None:
        result = await self.db.execute(select(RefreshToken).where(RefreshToken.token == token))
        return result.scalar_one_or_none()

    async def revoke_token(self, token: str) -> None:
        result = await self.db.execute(select(RefreshToken).where(RefreshToken.token == token))
        refresh_token = result.scalar_one_or_none()
        refresh_token.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)

        await self.db.commit()
        await self.db.refresh(refresh_token)


    async def delete_expired_tokens(self, user_id: str) -> None:
        await self.db.execute(
            delete(RefreshToken)
            .where(RefreshToken.user_id == user_id)
            .where(RefreshToken.expires_at < datetime.now(timezone.utc).replace(tzinfo=None))
        )
        await self.db.commit()

    async def delete_all_expired_tokens(self) -> None:
        await self.db.execute(
            delete(RefreshToken)
            .where(RefreshToken.expires_at < datetime.now(timezone.utc).replace(tzinfo=None))
        )
        await self.db.commit()