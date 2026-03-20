

from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from src.core.enums import PostType


class PostCreate(BaseModel):
    title: str
    body: Optional[str] = None
    media_url: Optional[str] = None
    link_url: Optional[str] = None
    community_id: str


class PostResponse(BaseModel):
    id: str
    title: str
    body: Optional[str] = None
    media_url: Optional[str] = None
    link_url: Optional[str] = None
    post_type: PostType
    community_id: str
    author_id: str
    vote_score: int
    comment_count: int
    is_removed: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PostUpdate(BaseModel):
    title: Optional[str] = None
    body: Optional[str] = None
    media_url: Optional[str] = None
    link_url: Optional[str] = None
    post_type: Optional[PostType] = None

    class Config:
        from_attributes = True