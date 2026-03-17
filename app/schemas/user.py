from typing import Optional
from datetime import datetime
from pydantic import BaseModel

from app.core.enums import UserRole


class UserCreate(BaseModel):
    username: str
    name: str
    email: str
    password: str

   


class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    name: str
    email: str
    karma: int
    about: Optional[str] = None
    role: UserRole
    avatar_url: Optional[str] = None
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    name: Optional[str] = None
    about: Optional[str] = None
    password: Optional[str] = None
    avatar_url: Optional[str] = None
    # do we allow to update username and email ?

    class Config:
        from_attributes = True




