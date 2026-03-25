from typing import List
from fastapi import APIRouter
from src.core.dependencies import current_user_dependency, db_dependency, user_service_dependency, post_service_dependency
from src.schemas.user import UserResponse, UserUpdate
from src.schemas.post import PostResponse
from src.schemas.community import CommunityResponse
from src.services.user import UserService
from src.services.post import PostService
from src.repositories.community_member import CommunityMemberRepository
from src.repositories.community import CommunityRepository
from sqlalchemy import select
from src.models.community import Community
from src.models.community_member import CommunityMember

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/me", response_model=UserResponse)
async def get_my_profile(user: current_user_dependency):
    return user

@router.put("/me", response_model=UserResponse)
async def update_my_profile(
    user: current_user_dependency,
    db: db_dependency,
    update: UserUpdate,
    service : user_service_dependency
):
    return await service.update_user(user.id, update)

@router.get("/me/posts", response_model=List[PostResponse])
async def get_my_posts(
    user: current_user_dependency,
    db: db_dependency,
    service: post_service_dependency,
    skip: int = 0,
    limit: int = 20
):
    return await service.get_by_author(user.id, skip, limit)

@router.get("/me/communities", response_model=List[CommunityResponse])
async def get_my_communities(
    user: current_user_dependency,
    db: db_dependency
):
    result = await db.execute(
        select(Community)
        .join(CommunityMember, CommunityMember.community_id == Community.id)
        .where(CommunityMember.user_id == user.id)
    )
    return result.scalars().all()

@router.get("/{username}", response_model=UserResponse)
async def get_user_profile(service: user_service_dependency, username: str, db: db_dependency):
    return await service.get_by_username(username)