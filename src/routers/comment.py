

from typing import List

from fastapi import APIRouter
from src.core.dependencies import current_user_dependency, comment_service_dependency
from src.schemas.comment import CommentCreate, CommentResponse, CommentUpdate

router = APIRouter(
    prefix="/comments",
    tags=["Comment"]
)


@router.post("/", response_model= CommentResponse, status_code=201)
async def create_comment(user: current_user_dependency, service: comment_service_dependency, comment: CommentCreate):
    return await service.create_comment(comment, user.id)

@router.get("/{comment_id}", response_model=CommentResponse, status_code=200)
async def get_single_comment(service: comment_service_dependency, comment_id: str):
    return await service.get_by_id(comment_id)

@router.put("/{comment_id}", response_model=CommentResponse, status_code=200)
async def update_comment(user: current_user_dependency, service: comment_service_dependency, comment_id: str, update: CommentUpdate):
    return await service.update_comment(comment_id, user.id, update)

@router.delete("/{comment_id}")
async def delete_comment(user: current_user_dependency, service: comment_service_dependency, comment_id: str):
    return await service.delete_comment(comment_id, user.id)