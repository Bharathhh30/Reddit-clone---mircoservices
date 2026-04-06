import uuid
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, field_validator


class CommentCreate(BaseModel):
    content: str
    post_id: uuid.UUID
    parent_id: Optional[uuid.UUID] = None


class CommentUpdate(BaseModel):
    content: str

    @field_validator("content")
    @classmethod
    def content_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("content cannot be empty")
        return v


class CommentResponse(BaseModel):
    id: uuid.UUID
    content: str
    post_id: uuid.UUID
    author_id: Optional[uuid.UUID]
    author_username: Optional[str] = None
    author_avatar_url: Optional[str] = None
    parent_id: Optional[uuid.UUID]
    path: str
    depth: int
    vote_score: int
    is_deleted: bool
    is_edited: bool
    user_vote: Optional[int] = None
    created_at: datetime
    replies: List["CommentResponse"] = []

    model_config = {"from_attributes": True}

CommentResponse.model_rebuild()
