from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from ..core.enums import PostType


class PostCreate(BaseModel):
    title: str
    body: Optional[str] = None
    media_url: Optional[str] = None
    link_url: Optional[str] = None
    community_id: uuid.UUID
    tags: Optional[list[str]] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "title": "My first post",
                "body": "Hello world",
                "media_url": "link",
                "link_url": "link",
                "community_id": "00000000-0000-0000-0000-000000000001",
                "tags": ["python", "fastapi"],
            }
        }
    }


class PostUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    media_url: Optional[str] = None
    link_url: Optional[str] = None
    tags: Optional[list[str]] = None


class PostResponse(BaseModel):
    id: uuid.UUID
    title: str
    body: Optional[str]
    media_url: Optional[str]
    link_url: Optional[str]
    post_type: PostType
    community_id: uuid.UUID
    author_id: uuid.UUID
    author_username: Optional[str] = None
    author_avatar_url: Optional[str] = None
    vote_score: int
    comment_count: int
    is_deleted: bool
    is_removed: bool
    user_vote: Optional[int] = None
    tags: list[str] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
