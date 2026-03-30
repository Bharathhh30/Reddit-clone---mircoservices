from typing import Annotated

from jose import jwt
from src.core.config import settings

from src.services.token import TokenService

from src.core.rate_limiter import check_login_rate_limit
from src.schemas.email_token import ForgotPasswordRequest, ResetPasswordRequest, VerifyEmailRequest
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from src.core.security import create_access_token, verify_password
from src.database import get_db
from src.schemas.user import RefreshTokenRequest, UserCreate, UserResponse, LogoutRequest
from src.core.redis import blacklist_token
from src.core.dependencies import get_current_user, db_dependency, current_user_dependency, user_service_dependency, email_token_service_dependency, refresh_token_service_dependency
from src.core.dependencies import oauth2_bearer
from datetime import datetime, timezone

router = APIRouter(
    prefix='/auth',
    tags=['Authentication']
)



@router.get("/me", response_model=UserResponse)
async def test(current_user: current_user_dependency):
    return current_user

@router.post("/register",response_model=UserResponse, status_code=201)
async def register(db: db_dependency, service : user_service_dependency, user_data: UserCreate):
    return await service.create_user(user_data)


@router.post("/login", status_code=200)
async def login(db: db_dependency, service : user_service_dependency, login_data: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request):
    await check_login_rate_limit(request.client.host)
    user = await service.user_repo.get_by_username(login_data.username)
    if not user :
        raise HTTPException(status_code=401, detail="User not exists please login")
    
    if not user or not verify_password(login_data.password,user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid Credentials")
    data = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role.value

    }
    token = create_access_token(data=data)
    token_service = TokenService(db)
    refresh_token_obj = await token_service.generate_refresh_token(str(user.id))
    return {
        "access_token": token,
        "refresh_token": refresh_token_obj.token,
        "token_type": "bearer"
    }

@router.post("/send-verification-email", status_code=200)
async def send_verification_email(current_user: current_user_dependency, service: email_token_service_dependency):
    return await service.send_verification_email(current_user.id)

@router.post("/verify-email", status_code=200)
async def verify_email(service: email_token_service_dependency, verify_email_request: VerifyEmailRequest):
    return await service.verify_email(verify_email_request.token)

@router.post("/forgot-password", status_code=200)
async def forget_password(service: email_token_service_dependency, forget_password_request: ForgotPasswordRequest ):
    return await service.send_password_reset_email(forget_password_request.email)

@router.post("/reset-password", status_code=201)
async def reset_password(service: email_token_service_dependency, reset_password_request: ResetPasswordRequest):
    return await service.reset_password(reset_password_request.token, reset_password_request.new_password)


@router.post("/refresh", status_code=200)
async def refresh_token(body: RefreshTokenRequest, service: refresh_token_service_dependency):
    new_token = await service.refresh_access_token(body.refresh_token)
    return {
        "access_token": new_token,
        "token_type": "bearer"
    }


@router.post("/logout", status_code=200)
async def logout(
    db: db_dependency,
    body: LogoutRequest,
    current_user: current_user_dependency,
    token: Annotated[str, Depends(oauth2_bearer)]
):
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    exp = payload.get("exp")
    remaining = exp - int(datetime.now(timezone.utc).timestamp())
    await blacklist_token(token, remaining)
    await TokenService(db).revoke_refresh_token(body.refresh_token)
    return {"message": "logged out"}