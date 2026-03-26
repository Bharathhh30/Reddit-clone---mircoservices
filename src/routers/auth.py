from typing import Annotated
from src.schemas.email_token import ForgotPasswordRequest, ResetPasswordRequest, VerifyEmailRequest
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from src.core.security import create_access_token, verify_password
from src.database import get_db
from src.schemas.user import UserCreate, UserResponse
from src.services.user import UserService
from src.core.dependencies import get_current_user, db_dependency, current_user_dependency, user_service_dependency, email_token_service_dependency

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
async def login(db: db_dependency, service : user_service_dependency, login_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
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
    return {
        "access_token": token,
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