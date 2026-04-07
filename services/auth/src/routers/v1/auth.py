

from ...schemas.auth import UserResponse, RegisterRequest, LoginRequest, RefreshTokenRequest, ForgetPasswordRequest, ResetPasswordRequest, MessageResponse, TokenResponse
from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from ...core.dependencies import db_dependency, auth_service_dependency, current_user_dependency

http_bearer = HTTPBearer()


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(data: RegisterRequest, service: auth_service_dependency, background_tasks: BackgroundTasks):
    return await service.register(data, background_tasks)

@router.get("/verify-email", response_model=MessageResponse)
async def verify_email_link(service: auth_service_dependency, token: str = Query(...)):
    return await service.verify_email(token)


@router.post("/login", response_model=TokenResponse)
async def login(data: LoginRequest, service: auth_service_dependency):
    return await service.login(data)

@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshTokenRequest, service: auth_service_dependency):
    return await service.refresh(data.refresh_token)

@router.post("/logout", response_model=MessageResponse)
async def logout(
    data: RefreshTokenRequest,
    service: auth_service_dependency,
    current_user: current_user_dependency,
    credentials: HTTPAuthorizationCredentials = Depends(http_bearer),
):
    return await service.logout(data.refresh_token, credentials.credentials)

@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(data: ForgetPasswordRequest, service: auth_service_dependency, background_tasks: BackgroundTasks):
    return await service.forgot_password(data.email, background_tasks)

@router.get("/reset-password", response_model=MessageResponse)
async def validate_reset_token(service: auth_service_dependency, token: str = Query(...)):
    return await service.validate_reset_token(token)

@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(data: ResetPasswordRequest, service: auth_service_dependency):
    return await service.reset_password(data.token, data.new_password)
