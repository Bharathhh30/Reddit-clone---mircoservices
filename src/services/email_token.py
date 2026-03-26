from datetime import datetime, timezone, timedelta

from src.core.enums import TokenPurpose, Subject
from src.core.security import hash_password
from src.core.utils import send_email
from fastapi import HTTPException
from src.repositories.email_token import EmailTokenRepository
from src.repositories.user import UserRepository
from sqlalchemy.ext.asyncio import AsyncSession
import secrets

class EmailTokenService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.email_token_repo = EmailTokenRepository(db)

    async def send_verification_email(self, user_id: str) -> None:
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="user not found")
        
        if user.is_verified:
            raise HTTPException(status_code=400, detail="already verified")
        
        await self.email_token_repo.delete_existing_token(user.id, TokenPurpose.EMAIL_VERIFICATION)

        
        random_token_string = secrets.token_urlsafe()
        await self.email_token_repo.create_token(user_id, random_token_string, TokenPurpose.EMAIL_VERIFICATION, expires_at=datetime.now(timezone.utc) + timedelta(hours=24))
        body = f"Your verification link: http://localhost:8000/auth/verify-email?token={random_token_string}"
        subject = Subject.EMAIL_SUBJECT
        await send_email(user.email, subject, body)


    async def verify_email(self, token: str) -> None:
        token_check = await self.email_token_repo.get_token(token)
        if not token_check:
            raise HTTPException(status_code=400, detail="token not found")
        
        if token_check.purpose != TokenPurpose.EMAIL_VERIFICATION:
            raise HTTPException(status_code=400, detail="wrong purpose")
        
        if datetime.now(timezone.utc).replace(tzinfo=None) > token_check.expires_at: 
            raise HTTPException(status_code=400, detail="token expired")
        
        user_id = token_check.user_id
        user = await self.user_repo.get_by_id(user_id)
        user.is_verified = True
        await self.email_token_repo.delete_existing_token(user_id, TokenPurpose.EMAIL_VERIFICATION) 

        await self.db.commit()
        await self.db.refresh(user)


    async def send_password_reset_email(self, email: str) -> None:
        user = await self.user_repo.get_by_email(email)
        if not user:
            raise HTTPException(status_code=404, detail="user not found")
        await self.email_token_repo.delete_existing_token(user.id, TokenPurpose.PASSWORD_RESET)
        random_token_string = secrets.token_urlsafe()
        await self.email_token_repo.create_token(user.id, random_token_string, TokenPurpose.PASSWORD_RESET, expires_at=datetime.now(timezone.utc) + timedelta(hours=1))
        body = f"Your password reset link: http://localhost:8000/auth/reset-password?token={random_token_string}" 
        subject = Subject.PASSWORD_SUBJECT
        await send_email(user.email, subject, body)

    async def reset_password(self, token: str, new_password: str) -> None:
        token_check = await self.email_token_repo.get_token(token)

        if not token_check:
            raise HTTPException(status_code=400, detail="token not found")
        
        if token_check.purpose != TokenPurpose.PASSWORD_RESET:
            raise HTTPException(status_code=400, detail="wrong purpose")
        
        if datetime.now(timezone.utc).replace(tzinfo=None) > token_check.expires_at: 
            raise HTTPException(status_code=400, detail="token expired")
        
        user = await self.user_repo.get_by_id(token_check.user_id)
        user.hashed_password = hash_password(new_password)
        await self.email_token_repo.delete_existing_token(user.id, TokenPurpose.PASSWORD_RESET) 

        await self.db.commit()
        await self.db.refresh(user)
