from datetime import datetime, timezone
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..models.refresh_token import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user_id: uuid.UUID, token_str: str, expires_at: datetime) -> RefreshToken:
        new_token = RefreshToken(
            user_id=user_id,
            token=token_str,
            expires_at=expires_at
        )
        self.db.add(new_token)
        await self.db.commit()
        return new_token


    async def get_by_token(self, token: str) -> RefreshToken | None:
        result = await self.db.execute(select(RefreshToken).where(RefreshToken.token == token))
        return result.scalar_one_or_none()

    
    async def revoke(self, token_id: uuid.UUID) -> None:
        result = await self.db.execute(select(RefreshToken).where(RefreshToken.id == token_id))
        token = result.scalar_one_or_none()

        if not token:
            return None
        
        token.is_revoked = True
        token.revoked_at = datetime.now(timezone.utc)
        await self.db.commit()
        
    
    async def revoke_all_for_user(self, user_id: uuid.UUID) -> None:
        await self.db.execute(
            delete(RefreshToken).where(RefreshToken.user_id == user_id)
        )
        await self.db.commit()
      
    async def delete_expired(self) -> None:
        await self.db.execute(
            delete(RefreshToken).where(RefreshToken.expires_at < datetime.now(timezone.utc))
        )
        await self.db.commit()
    