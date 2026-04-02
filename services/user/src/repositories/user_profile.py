from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from ..models.user_profile import UserProfile
from ..schemas.user import UpdateProfileRequest


class UserProfileRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, user_id: UUID, username: str, name: str) -> UserProfile:
        user_profile = UserProfile(
            id=user_id,
            username=username,
            name=name
        )
        self.db.add(user_profile)
        await self.db.commit()
        return user_profile

    async def get_by_id(self, user_id: UUID) -> UserProfile | None:
        result = await self.db.execute(
            select(UserProfile).where(UserProfile.id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> UserProfile | None:
        result = await self.db.execute(
            select(UserProfile).where(UserProfile.username == username)
        )
        return result.scalar_one_or_none()

    async def update(self, user_id: UUID, data: UpdateProfileRequest) -> UserProfile:
        await self.db.execute(
            update(UserProfile)
            .where(UserProfile.id == user_id)
            .values(**data.model_dump(exclude_none=True))
        )
        await self.db.commit()
        updated = await self.get_by_id(user_id)
        return updated
