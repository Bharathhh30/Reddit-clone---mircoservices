from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.enums import CommunityRole, UserRole
from src.repositories.comment import CommentRepository
from src.repositories.community import CommunityRepository
from src.repositories.community_member import CommunityMemberRepository
from src.repositories.post import PostRepository
from src.repositories.user import UserRepository
from src.schemas.dashboard import (
    AdminDashboardResponse,
    HealthScoreSummary,
    MemberDashboardResponse,
    ModeratorDashboardResponse,
)
from src.schemas.post import PostResponse


class DashboardService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.post_repo = PostRepository(db)
        self.comment_repo = CommentRepository(db)
        self.community_repo = CommunityRepository(db)
        self.member_repo = CommunityMemberRepository(db)

    async def get_admin_dashboard(self, current_user) -> AdminDashboardResponse:
        if current_user.role != UserRole.ADMIN:
            raise HTTPException(status_code=403, detail="Admin access required")

        summary = await self.community_repo.get_health_score_summary()

        return AdminDashboardResponse(
            total_users=await self.user_repo.get_total_count(),
            new_users_this_week=await self.user_repo.get_new_users_this_week_count(),
            total_communities=await self.community_repo.get_total_count(),
            total_posts=await self.post_repo.get_total_count(),
            removed_posts=await self.post_repo.get_removed_count(),
            total_comments=await self.comment_repo.get_total_count(),
            health_score_summary=HealthScoreSummary(**summary),
        )

    async def get_moderator_dashboard(self, community_id: str, current_user) -> ModeratorDashboardResponse:
        member = await self.member_repo.get_member(current_user.id, community_id)
        if not member or member.role not in (CommunityRole.MODERATOR, CommunityRole.CREATOR):
            raise HTTPException(status_code=403, detail="Moderator access required")

        community = await self.community_repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")

        top_posts = await self.post_repo.get_top_posts_by_community(community_id)

        return ModeratorDashboardResponse(
            community_id=community_id,
            member_count=community.member_count,
            post_count=community.post_count,
            removed_posts=await self.post_repo.get_removed_count_by_community(community_id),
            new_members_this_week=await self.member_repo.get_new_members_this_week_count(community_id),
            health_score=community.health_score,
            top_posts=[PostResponse.model_validate(p) for p in top_posts],
        )

    async def get_member_dashboard(self, current_user) -> MemberDashboardResponse:
        return MemberDashboardResponse(
            karma=current_user.karma,
            total_posts= await self.post_repo.get_by_author_count(current_user.id),
            total_comments=await self.comment_repo.get_by_user_count(current_user.id),
            communities_joined=await self.member_repo.get_communities_joined_count(current_user.id),
        )