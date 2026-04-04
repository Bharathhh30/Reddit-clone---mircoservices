from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.user_profile import UserProfileRepository
from ..schemas.user import UpdateProfileRequest, UserProfileResponse
from ..core.rabbitmq import publish_user_updated
from ..core.redis import get_cached, set_cached, invalidate


class UserProfileService:
    def __init__(self, db: AsyncSession):
        self.repo = UserProfileRepository(db)

    async def get_profile(self, user_id: UUID) -> UserProfileResponse:
        cache_key = f"user:profile:{user_id}"
        cached = await get_cached(cache_key)
        if cached:
            return UserProfileResponse(**cached)

        profile = await self.repo.get_by_id(user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")
        response = UserProfileResponse.model_validate(profile)
        await set_cached(cache_key, response.model_dump())
        return response

    async def get_profile_by_username(self, username: str) -> UserProfileResponse:
        cache_key = f"user:username:{username}"
        cached = await get_cached(cache_key)
        if cached:
            return UserProfileResponse(**cached)

        profile = await self.repo.get_by_username(username)
        if not profile:
            raise HTTPException(status_code=404, detail="User not found")
        response = UserProfileResponse.model_validate(profile)
        await set_cached(cache_key, response.model_dump())
        return response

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
        await invalidate(f"user:profile:{user_id}")
        await invalidate(f"user:username:{updated.username}")
        return UserProfileResponse.model_validate(updated)

    async def create_profile(self, user_id: UUID, username: str, name: str) -> None:
        existing = await self.repo.get_by_id(user_id)
        if existing:
            return
        await self.repo.create(user_id, username, name)
