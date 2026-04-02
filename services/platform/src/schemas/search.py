from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class PostSearchResult(BaseModel):
    post_id: UUID
    title: str
    body: str | None
    post_type: str
    author_id: UUID
    community_id: UUID
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CommunitySearchResult(BaseModel):
    community_id: UUID
    name: str
    slug: str
    description: str | None
    community_type: str
    creator_id: UUID
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CommentSearchResult(BaseModel):
    comment_id: UUID
    body: str
    post_id: UUID
    post_title: str
    author_id: UUID
    community_id: UUID
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class UserSearchResult(BaseModel):
    user_id: UUID
    username: str
    name: str | None
    avatar_url: str | None
    about: str | None
    karma: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class SearchResponse(BaseModel):
    posts: list[PostSearchResult] = []
    communities: list[CommunitySearchResult] = []
    comments: list[CommentSearchResult] = []
    people: list[UserSearchResult] = []
