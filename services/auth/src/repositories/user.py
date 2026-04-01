

import uuid
from ..schemas.auth import UserCreateRequest
from sqlalchemy import select
from ..core.enums import UserRole
from ..models.user import User
from sqlalchemy.ext.asyncio import AsyncSession


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user: UserCreateRequest, hashed_password: str) -> User:
        user_model = User(
            username = user.username,
            name = user.name,
            email = user.email,
            hashed_password = hashed_password,

        )
        self.db.add(user_model)
        await self.db.commit()
        await self.db.refresh(user_model)
        return user_model


    async def get_by_id(self, user_id: uuid.UUID) -> User | None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()


    async def get_by_email(self, email: str) -> User | None:
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()


    async def get_by_username(self, username: str) -> User | None:
        result = await self.db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    
    async def update_verified(self, user_id: uuid.UUID) -> None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            return None
        user.is_verified = True
        await self.db.commit()

    async def update_password(self, user_id: uuid.UUID, hashed_password: str) -> None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return None
        
        user.hashed_password = hashed_password
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def update_role(self, user_id: uuid.UUID, role: UserRole) -> None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if not user:
            return None
        
        user.role = role
        await self.db.commit()
        await self.db.refresh(user)
        return user