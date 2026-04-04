import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from ..schemas.comment import CommentCreate, CommentUpdate, CommentResponse
from ..core.dependencies import CurrentUser, CommentServiceDep

router = APIRouter(prefix="/comments", tags=["comments"])


@router.post("/", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    data: CommentCreate,
    auth_user: CurrentUser,
    svc: CommentServiceDep,
):
    return await svc.create_comment(data, auth_user.id, auth_user.username, auth_user.avatar_url)


@router.get("/post/{post_id}", response_model=List[CommentResponse])
async def get_post_comments(post_id: uuid.UUID, svc: CommentServiceDep):
    return await svc.get_post_comments(post_id)


@router.put("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: uuid.UUID,
    data: CommentUpdate,
    auth_user: CurrentUser,
    svc: CommentServiceDep,
):
    return await svc.update_comment(comment_id, data, auth_user.id)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: uuid.UUID,
    auth_user: CurrentUser,
    svc: CommentServiceDep,
):
    await svc.delete_comment(comment_id, auth_user.id)
