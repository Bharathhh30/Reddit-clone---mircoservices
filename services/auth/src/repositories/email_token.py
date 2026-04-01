from datetime import datetime, timezone
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from ..models.email_token import EmailToken
from ..core.enums import TokenPurpose

class EmailTokenRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user_id:uuid.UUID, token_str: str, purpose: TokenPurpose, expires_at: datetime) -> EmailToken:
        new_token = EmailToken(
            user_id=user_id,
            token=token_str,
            purpose=purpose,
            expires_at=expires_at
        )

        self.db.add(new_token)
        await self.db.commit()
        return new_token
    

    async def get_by_token(self, token: str) -> EmailToken | None:
        result = await self.db.execute(select(EmailToken).where(EmailToken.token == token))
        return result.scalar_one_or_none()

    
    async def mark_used(self, token_id: uuid.UUID) -> None:
        result = await self.db.execute(select(EmailToken).where(EmailToken.id == token_id))
        token = result.scalar_one_or_none()
        token.is_used = True
        await self.db.commit()
        

    async def delete_expired(self) -> None:
        await self.db.execute(
            delete(EmailToken).where(EmailToken.expires_at < datetime.now(timezone.utc))
        )

        await self.db.commit()
