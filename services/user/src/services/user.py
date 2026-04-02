from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.user_profile import UserProfileRepository
from ..schemas.user import UpdateProfileRequest, UserProfileResponse
from ..core.rabbitmq import publish_user_updated


class UserProfileService:
    def __init__(self, db: AsyncSession):
        self.repo = UserProfileRepository(db)

    async def get_profile(self, user_id: UUID) -> UserProfileResponse:
        profile = await self.repo.get_by_id(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")
        return UserProfileResponse.model_validate(profile)

    async def get_profile_by_username(self, username: str) -> UserProfileResponse:
        profile = await self.repo.get_by_username(username)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")
        return UserProfileResponse.model_validate(profile)

    async def update_profile(self, user_id: UUID, data: UpdateProfileRequest) -> UserProfileResponse:
        profile = await self.repo.get_by_id(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")
        updated = await self.repo.update(user_id, data)
        await publish_user_updated(
            user_id=str(updated.id),
            username=updated.username,
            name=updated.name,
            avatar_url=updated.avatar_url,
            about=updated.about,
        )
        return UserProfileResponse.model_validate(updated)

    async def create_profile(self, user_id: UUID, username: str, name: str) -> None:
        existing = await self.repo.get_by_id(user_id)
        if existing:
            return
        await self.repo.create(user_id, username, name)
