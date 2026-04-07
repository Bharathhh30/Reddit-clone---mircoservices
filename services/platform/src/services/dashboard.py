from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.dashboard import DashboardRepository
from ..schemas.dashboard import AdminDashboardResponse, ModeratorDashboardResponse, MeDashboardResponse, BannedUserInfo
from ..schemas.search import PostSearchResult


class DashboardService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = DashboardRepository(db)

    async def get_admin_dashboard(self, user_id: UUID) -> AdminDashboardResponse:
        user = await self.repo.get_user_search(user_id)
        if not user or user.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Admin access required")

        week_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
        total_users, new_users, total_communities, total_posts, total_comments = (
            await self.repo.count_users(),
            await self.repo.count_new_users_since(week_ago),
            await self.repo.count_communities(),
            await self.repo.count_posts(),
            await self.repo.count_comments(),
        )
        return AdminDashboardResponse(
            total_users=total_users,
            new_users_this_week=new_users,
            total_communities=total_communities,
            total_posts=total_posts,
            total_comments=total_comments,
        )

    async def get_moderator_dashboard(
        self, community_id: UUID, user_id: UUID
    ) -> ModeratorDashboardResponse:
        user = await self.repo.get_user_search(user_id)
        community = await self.repo.get_community_search(community_id)

        stats = await self.repo.get_community_stats(community_id)
        recent_posts = await self.repo.get_recent_posts(community_id, limit=5)
        active_bans = await self.repo.get_active_bans(community_id)

        # Look up usernames for banned users
        ban_user_ids = [b.user_id for b in active_bans]
        username_map: dict = {}
        if ban_user_ids:
            from sqlalchemy import select
            from ..models.user_search import UserSearch
            result = await self.db.execute(
                select(UserSearch.user_id, UserSearch.username).where(
                    UserSearch.user_id.in_(ban_user_ids)
                )
            )
            username_map = {row.user_id: row.username for row in result.all()}

        return ModeratorDashboardResponse(
            community_id=community_id,
            member_count=stats.member_count if stats else 0,
            post_count=stats.post_count if stats else 0,
            comment_count=stats.comment_count if stats else 0,
            recent_posts=[PostSearchResult.model_validate(p) for p in recent_posts],
            banned_users=[
                BannedUserInfo(
                    user_id=b.user_id,
                    username=username_map.get(b.user_id),
                    banned_by=b.banned_by,
                    reason=b.reason,
                    banned_until=b.banned_until,
                )
                for b in active_bans
            ],
        )

    async def get_me_dashboard(self, user_id: UUID) -> MeDashboardResponse:
        user = await self.repo.get_user_search(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        stats = await self.repo.get_user_stats(user_id)
        return MeDashboardResponse(
            user_id=user_id,
            username=user.username,
            karma=stats.karma if stats else 0,
            total_posts=stats.post_count if stats else 0,
            total_comments=stats.comment_count if stats else 0,
            communities_joined=stats.communities_joined if stats else 0,
        )
