import uuid
from typing import List
from fastapi import APIRouter, Depends, status
from ..schemas.comment import CommentCreate, CommentUpdate, CommentResponse
from ..core.dependencies import CurrentUser, CommentServiceDep

router = APIRouter(prefix="/comments", tags=["comments"])


@router.post("/", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    data: CommentCreate,
    user_id: CurrentUser,
    svc: CommentServiceDep,
):
    return await svc.create_comment(data, user_id)


@router.get("/post/{post_id}", response_model=List[CommentResponse])
async def get_post_comments(post_id: uuid.UUID, svc: CommentServiceDep):
    return await svc.get_post_comments(post_id)


@router.put("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: uuid.UUID,
    data: CommentUpdate,
    user_id: CurrentUser,
    svc: CommentServiceDep,
):
    return await svc.update_comment(comment_id, data, user_id)


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: uuid.UUID,
    user_id: CurrentUser,
    svc: CommentServiceDep,
):
    await svc.delete_comment(comment_id, user_id)
