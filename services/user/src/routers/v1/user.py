from fastapi import APIRouter
from ...schemas.user import UserProfileResponse, UpdateProfileRequest
from ...core.dependencies import user_service_dependency, current_user_dependency

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserProfileResponse)
async def get_my_profile(
    current_user: current_user_dependency,
    service: user_service_dependency
):
    return await service.get_profile(current_user)


@router.put("/me", response_model=UserProfileResponse)
async def update_my_profile(
    data: UpdateProfileRequest,
    current_user: current_user_dependency,
    service: user_service_dependency
):
    return await service.update_profile(current_user, data)


@router.get("/{username}", response_model=UserProfileResponse)
async def get_user_profile(username: str, service: user_service_dependency):
    return await service.get_profile_by_username(username)
