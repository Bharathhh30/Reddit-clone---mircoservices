import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from ..schemas.post import PostCreate, PostUpdate, PostResponse
from ..services.post import PostService
from ..core.dependencies import current_user_dependency, post_service_dependency 

router = APIRouter(prefix="/posts", tags=["posts"])


# Static-prefix routes MUST come before /{post_id} to avoid route shadowing
@router.get("/community/{community_id}", response_model=List[PostResponse])
async def list_community_posts(
    community_id: uuid.UUID,
    svc: post_service_dependency,
    limit: int = 20,
    offset: int = 0,
    sort: str = "hot",
):
    if sort not in ("hot", "new", "top"):
        sort = "hot"
    return await svc.list_community_posts(community_id, limit, offset, sort)


@router.get("/community/{community_id}/removed", response_model=List[PostResponse])
async def list_removed_posts(
    community_id: uuid.UUID,
    svc: post_service_dependency,
    auth_user: current_user_dependency,
    limit: int = 20,
    offset: int = 0,
):
    """Mod dashboard — list all soft-removed posts in a community."""
    return await svc.list_removed_posts(community_id, limit, offset)


@router.get("/user/{author_id}", response_model=List[PostResponse])
async def list_user_posts(
    author_id: uuid.UUID,
    svc: post_service_dependency,
    limit: int = 20,
    offset: int = 0,
):
    return await svc.list_user_posts(author_id, limit, offset)


@router.post("/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    data: PostCreate,
    auth_user: current_user_dependency,
    svc: post_service_dependency,
):
    return await svc.create_post(data, auth_user.id, auth_user.username, auth_user.avatar_url)


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(post_id: uuid.UUID, svc: post_service_dependency):
    return await svc.get_post(post_id)


@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: uuid.UUID,
    data: PostUpdate,
    auth_user: current_user_dependency,
    svc: post_service_dependency,
):
    return await svc.update_post(post_id, data, auth_user.id)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: uuid.UUID,
    auth_user: current_user_dependency,
    svc: post_service_dependency,
):
    await svc.delete_post(post_id, auth_user.id)


@router.post("/{post_id}/remove", response_model=PostResponse)
async def remove_post(
    post_id: uuid.UUID,
    auth_user: current_user_dependency,
    svc: post_service_dependency,
):
    """Moderator soft-remove."""
    return await svc.remove_post(post_id, auth_user.id)


@router.post("/{post_id}/restore", response_model=PostResponse)
async def restore_post(
    post_id: uuid.UUID,
    auth_user: current_user_dependency,
    svc: post_service_dependency,
):
    """Moderator undo a soft-remove."""
    return await svc.restore_post(post_id, auth_user.id)
