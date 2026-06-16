

from typing import List

from fastapi import APIRouter

from src.core.dependencies import current_user_dependency, post_service_dependency, comment_service_dependency
from src.schemas.comment import CommentResponse
from src.schemas.post import PostCreate, PostResponse, PostUpdate


router = APIRouter(
    prefix="/posts",
    tags=["Posts"]
)


@router.post("/",response_model=PostResponse, status_code=201)
async def create_post(user: current_user_dependency, service: post_service_dependency, post: PostCreate):
    return await service.create_post(post, user.id)

@router.get("/",response_model=List[PostResponse], status_code=200) # this is for feed i geuss
async def get_all_posts(service: post_service_dependency, skip: int = 0, limit: int = 20):
    return await service.get_all(skip, limit)

@router.get("/community/{community_id}", response_model=List[PostResponse], status_code=200)
async def get_community_posts(service: post_service_dependency, community_id: str, skip: int = 0, limit: int = 20, sort: str = "hot"):
    return await service.get_by_community(community_id, skip, limit, sort)

@router.get("/author/{author_id}", response_model=List[PostResponse], status_code=200)
async def get_author_posts(service: post_service_dependency, author_id: str, skip: int = 0, limit: int = 20):
    return await service.get_by_author(author_id, skip, limit)

@router.get("/{post_id}", response_model=PostResponse, status_code=200)
async def get_single_post(service: post_service_dependency, post_id: str):
    return await service.get_by_id(post_id)

@router.put("/{post_id}",response_model=PostResponse, status_code=200)
async def update_post(user: current_user_dependency, service: post_service_dependency, post_id: str, update: PostUpdate):
    return await service.update_post(post_id, update, user.id)

@router.delete("/{post_id}")
async def delete_post(user: current_user_dependency, service: post_service_dependency, post_id: str):
    return await service.delete_post(post_id, user.id)

@router.get("/{post_id}/comments", response_model=List[CommentResponse], status_code=200)
async def get_threaded_comments(service: comment_service_dependency, post_id: str):
    return await service.get_comments_for_post(post_id)