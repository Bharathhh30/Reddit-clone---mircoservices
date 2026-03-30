from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.user import User
from src.schemas.user import UserCreate, UserUpdate


class UserRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, user_id: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
        

    async def get_by_username(self, username: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    async def update_user(self, user_id:str, update: UserUpdate) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            return None

        update_data = update.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(user, field, value)

        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def delete_user(self, user_id: str):
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            return False
        
        await self.db.delete(user)
        await self.db.commit()
        return True

    async def get_all_users(self) -> List[User]:
        result = await self.db.execute(select(User))
        return result.scalars().all()

    async def create_user(self, user: UserCreate, hashed_password: str) -> User:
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
    

    async def search(self, query: str, skip: int, limit: int) -> List[User]:
        result = await self.db.execute(
            select(User)
            .where(or_(
                func.lower(User.username).like(f"%{query.lower()}%"),
                func.lower(User.name).like(f"%{query.lower()}%")
            ))
            .where(User.is_active == True)
            .offset(skip).limit(limit)
        )

        return result.scalars().all()

    async def get_total_count(self) -> int:
        result = await self.db.execute(select(func.count()).select_from(User))
        return result.scalar()

    async def get_new_users_this_week_count(self) -> int:
        one_week_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
        result = await self.db.execute(
            select(func.count()).select_from(User).where(User.created_at >= one_week_ago)
        )
        return result.scalar()

    async def update_karma(self, user_id: str, delta: int) -> None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user:
            user.karma += delta
            await self.db.commit()