from uuid import UUID
from datetime import datetime
from pydantic import BaseModel

from .search import PostSearchResult


class BannedUserInfo(BaseModel):
    user_id: UUID
    username: str | None = None
    banned_by: UUID
    reason: str | None
    banned_until: datetime


class AdminDashboardResponse(BaseModel):
    total_users: int
    new_users_this_week: int
    total_communities: int
    total_posts: int
    total_comments: int


class ModeratorDashboardResponse(BaseModel):
    community_id: UUID
    member_count: int
    post_count: int
    comment_count: int
    recent_posts: list[PostSearchResult]
    banned_users: list[BannedUserInfo]


class MeDashboardResponse(BaseModel):
    user_id: UUID
    username: str
    karma: int
    total_posts: int
    total_comments: int
    communities_joined: int
