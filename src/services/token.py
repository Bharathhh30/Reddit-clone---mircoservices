from fastapi import HTTPException
from src.repositories.user import UserRepository
from src.core.security import create_access_token
from src.repositories.refresh_token import RefreshTokenRepository
from sqlalchemy.ext.asyncio import AsyncSession
import secrets
from datetime import datetime, timezone, timedelta



class TokenService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.refresh_token_repo = RefreshTokenRepository(db)
        self.user_repo = UserRepository(db)


    async def generate_refresh_token(self, user_id: str):
        token = secrets.token_urlsafe(32)
        refresh_token = await self.refresh_token_repo.create_token(user_id, token, expires_at= datetime.now(timezone.utc).replace(tzinfo=None)+ timedelta(days=7))
        return refresh_token
    
    async def refresh_access_token(self, refresh_token: str):
        token = await self.refresh_token_repo.get_token(refresh_token)
        if not token:
            raise HTTPException(status_code=401, detail="unauthorized , token does not exist")

        if token.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
            raise HTTPException(status_code=401, detail="token expired")
        
        if  token.revoked_at is not None:
            raise HTTPException(status_code=401, detail="revoked")
        
        user = await self.user_repo.get_by_id(token.user_id)
        data = {
            "sub": user.id,
            "username": user.username,
            "role": user.role.value
        }
        return create_access_token(data)

    async def revoke_refresh_token(self, refresh_token: str):
        await self.refresh_token_repo.revoke_token(refresh_token)