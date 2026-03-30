from pydantic import BaseModel
from src.schemas.post import PostResponse


class HealthScoreSummary(BaseModel):
    avg: float
    min: float
    max: float


class AdminDashboardResponse(BaseModel):
    total_users: int
    new_users_this_week: int
    total_communities: int
    total_posts: int
    removed_posts: int
    total_comments: int
    health_score_summary: HealthScoreSummary


class ModeratorDashboardResponse(BaseModel):
    community_id: str
    member_count: int
    post_count: int
    removed_posts: int
    new_members_this_week: int
    health_score: float | None
    top_posts: list[PostResponse]


class MemberDashboardResponse(BaseModel):
    karma: int
    total_posts: int
    total_comments: int
    communities_joined: int