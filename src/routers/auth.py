from typing import Annotated
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import APIRouter, Depends, HTTPException

from src.core.security import create_access_token, verify_password
from src.database import get_db
from src.schemas.user import UserCreate, UserLogin, UserResponse
from src.services.user import UserService


router = APIRouter(
    prefix='/auth',
    tags=['Authentication']
)


db_dependency = Annotated[AsyncSession, Depends(get_db)]

@router.get("/test")
async def test():
    return {"message": "auth router works"}

@router.post("/register",response_model=UserResponse, status_code=201)
async def register(db: db_dependency,user_data: UserCreate):
    service = UserService(db)
    await service.create_user(user_data)



@router.post("/login", status_code=200)
async def login(db: db_dependency,login_data: UserLogin):
    service = UserService(db)
    user = await service.user_repo.get_by_email(login_data.email)
    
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
