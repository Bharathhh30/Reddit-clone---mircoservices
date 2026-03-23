

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    content: str
    post_id: str
    parent_id: Optional[str] = None


class CommentResponse(BaseModel):
    id: str
    content: str
    post_id: str
    author_id: Optional[str] = None
    parent_id: Optional[str] = None
    path: str
    depth: int
    vote_score: int
    is_deleted: bool
    is_edited: bool
    created_at: datetime
    replies: List["CommentResponse"] = []
    

    class Config:
        from_attributes = True

CommentResponse.model_rebuild()

class CommentUpdate(BaseModel):
    content: str = Field(min_length=1)