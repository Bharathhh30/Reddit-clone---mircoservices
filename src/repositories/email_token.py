from datetime import datetime, timezone

from src.core.enums import TokenPurpose
from src.models.email_token import EmailToken
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

class EmailTokenRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_token(self, user_id:str, token: str, purpose: TokenPurpose, expires_at: datetime) -> EmailToken:
        new_token = EmailToken(
            user_id=user_id,
            token=token,
            purpose=purpose,
            expires_at=expires_at
        )

        self.db.add(new_token)
        await self.db.commit()
        return new_token
    
    async def get_token(self, token: str) -> EmailToken | None:
        result = await self.db.execute(select(EmailToken).where(EmailToken.token == token))
        return result.scalar_one_or_none()

        
    async def delete_existing_token(self,user_id: str, purpose: TokenPurpose) -> None:
        await self.db.execute(
            delete(EmailToken).where(EmailToken.user_id == user_id).where(EmailToken.purpose == purpose)
        )

        await self.db.commit()

    async def delete_existing_tokens(self) -> None:
        await self.db.execute(
            delete(EmailToken).where(EmailToken.expires_at < datetime.now(timezone.utc).replace(tzinfo=None))
        )

        await self.db.commit()