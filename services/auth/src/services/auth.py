from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import secrets

import aiosmtplib
from ..core.enums import TokenPurpose
from fastapi import BackgroundTasks, HTTPException
from ..core.config import settings
from ..core.redis import blacklist_token
from sqlalchemy.ext.asyncio import AsyncSession
from ..repositories.user import UserRepository
from ..repositories.email_token import EmailTokenRepository
from ..repositories.refresh_token import RefreshTokenRepository
from ..schemas.auth import RegisterRequest, UserResponse, MessageResponse, LoginRequest, TokenResponse
from ..core.security import hash_password, verify_password, create_access_token, create_refresh_token
from ..core.rabbitmq import publish_user_created


class AuthService:
    def __init__(self, db: AsyncSession):
        self.user_repo = UserRepository(db)
        self.email_token_repo = EmailTokenRepository(db)
        self.refresh_token_repo = RefreshTokenRepository(db)

    async def _send_email(self, to: str, subject: str, body: str):
        message = EmailMessage()
        message["From"] = settings.SMTP_USER
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            use_tls=False,
            start_tls=True,
        )

    async def register(self, data: RegisterRequest, background_tasks: BackgroundTasks) -> UserResponse:
        if await self.user_repo.get_by_email(data.email):
            raise HTTPException(status_code=400, detail="Email already registered")
        if await self.user_repo.get_by_username(data.username):
            raise HTTPException(status_code=400, detail="Username already taken")

        hashed_password = hash_password(data.password)
        user = await self.user_repo.create(data, hashed_password)

        # Create email verification token and send email in background
        token = secrets.token_urlsafe()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
        await self.email_token_repo.create(user.id, token, TokenPurpose.EMAIL_VERIFICATION, expires_at)
        body = f"Verify your email: http://localhost:8001/auth/verify-email?token={token}"
        background_tasks.add_task(self._send_email, user.email, "Email Verification", body)

        # Publish user.created event to RabbitMQ
        await publish_user_created(
            user_id=str(user.id),
            username=user.username,
            name=user.name,
            email=user.email,
            avatar_url=user.avatar_url,
            about=user.about,
            karma=user.karma,
            role=user.role.value,
            created_at=user.created_at.isoformat(),
        )

        return UserResponse.model_validate(user)

    async def verify_email(self, token: str) -> MessageResponse:
        token_record = await self.email_token_repo.get_by_token(token)
        if not token_record:
            raise HTTPException(status_code=400, detail="Invalid token")
        if token_record.is_used:
            raise HTTPException(status_code=400, detail="Token already used")
        if token_record.purpose != TokenPurpose.EMAIL_VERIFICATION:
            raise HTTPException(status_code=400, detail="Wrong token purpose")
        if token_record.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Token expired")

        await self.email_token_repo.mark_used(token_record.id)
        await self.user_repo.update_verified(token_record.user_id)
        return MessageResponse(message="Email verified successfully")

    async def login(self, data: LoginRequest) -> TokenResponse:
        user = await self.user_repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        if not user.is_verified:
            raise HTTPException(status_code=403, detail="Email not verified")

        access_token = create_access_token(str(user.id), user.role.value, user.username, user.avatar_url or "")
        refresh_token = create_refresh_token(str(user.id))

        # Store refresh token in DB
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        await self.refresh_token_repo.create(user.id, refresh_token, expires_at)

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    async def refresh(self, refresh_token: str) -> TokenResponse:
        token_record = await self.refresh_token_repo.get_by_token(refresh_token)
        if not token_record or token_record.is_revoked:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        if token_record.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=401, detail="Refresh token expired")

        # Revoke old token, issue new pair
        await self.refresh_token_repo.revoke(token_record.id)
        user = await self.user_repo.get_by_id(token_record.user_id)

        access_token = create_access_token(str(user.id), user.role.value, user.username, user.avatar_url or "")
        new_refresh_token = create_refresh_token(str(user.id))
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        await self.refresh_token_repo.create(user.id, new_refresh_token, expires_at)

        return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)

    async def logout(self, refresh_token: str, access_token: str) -> MessageResponse:
        # Blacklist the access token in Redis for its remaining lifetime
        from ..core.security import decode_token
        try:
            payload = decode_token(access_token)
            exp = payload.get("exp")
            if exp:
                remaining = exp - int(datetime.now(timezone.utc).timestamp())
                await blacklist_token(access_token, remaining)
        except Exception:
            pass  # Token already expired or invalid — nothing to blacklist

        token_record = await self.refresh_token_repo.get_by_token(refresh_token)
        if token_record:
            await self.refresh_token_repo.revoke(token_record.id)
        return MessageResponse(message="Logged out successfully")

    async def forgot_password(self, email: str, background_tasks: BackgroundTasks) -> MessageResponse:
        user = await self.user_repo.get_by_email(email)
        # Always return 200 — don't reveal if email exists (security)
        if not user:
            return MessageResponse(message="If that email exists, a reset link has been sent")

        token = secrets.token_urlsafe()
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        await self.email_token_repo.create(user.id, token, TokenPurpose.PASSWORD_RESET, expires_at)
        body = f"Reset your password: http://localhost:8001/auth/reset-password?token={token}"
        background_tasks.add_task(self._send_email, user.email, "Password Reset", body)
        return MessageResponse(message="If that email exists, a reset link has been sent")

    async def validate_reset_token(self, token: str) -> MessageResponse:
        token_record = await self.email_token_repo.get_by_token(token)
        if not token_record or token_record.is_used:
            raise HTTPException(status_code=400, detail="Invalid or already used token")
        if token_record.purpose != TokenPurpose.PASSWORD_RESET:
            raise HTTPException(status_code=400, detail="Wrong token purpose")
        if token_record.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Token expired")
        return MessageResponse(message="Token is valid. Submit your new password to POST /auth/reset-password")

    async def reset_password(self, token: str, new_password: str) -> MessageResponse:
        token_record = await self.email_token_repo.get_by_token(token)
        if not token_record:
            raise HTTPException(status_code=400, detail="Invalid token")
        if token_record.is_used:
            raise HTTPException(status_code=400, detail="Token already used")
        if token_record.purpose != TokenPurpose.PASSWORD_RESET:
            raise HTTPException(status_code=400, detail="Wrong token purpose")
        if token_record.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Token expired")

        hashed = hash_password(new_password)
        await self.user_repo.update_password(token_record.user_id, hashed)
        await self.email_token_repo.mark_used(token_record.id)
        return MessageResponse(message="Password reset successfully")