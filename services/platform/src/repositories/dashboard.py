from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.user_search import UserSearch
from ..models.user_stats import UserStats
from ..models.community_search import CommunitySearch
from ..models.community_stats import CommunityStats
from ..models.post_search import PostSearch
from ..models.comment_search import CommentSearch
from ..models.community_ban_record import CommunityBanRecord


class DashboardRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # --- Admin ---

    async def count_users(self) -> int:
        result = await self.db.execute(select(func.count(UserSearch.id)))
        return result.scalar_one()

    async def count_new_users_since(self, since: datetime) -> int:
        result = await self.db.execute(
            select(func.count(UserSearch.id)).where(UserSearch.created_at >= since)
        )
        return result.scalar_one()

    async def count_communities(self) -> int:
        result = await self.db.execute(select(func.count(CommunitySearch.id)))
        return result.scalar_one()

    async def count_posts(self) -> int:
        result = await self.db.execute(select(func.count(PostSearch.id)))
        return result.scalar_one()

    async def count_comments(self) -> int:
        result = await self.db.execute(select(func.count(CommentSearch.id)))
        return result.scalar_one()

    # --- Moderator ---

    async def get_community_stats(self, community_id: UUID) -> CommunityStats | None:
        result = await self.db.execute(
            select(CommunityStats).where(CommunityStats.community_id == community_id)
        )
        return result.scalar_one_or_none()

    async def get_community_search(self, community_id: UUID) -> CommunitySearch | None:
        result = await self.db.execute(
            select(CommunitySearch).where(CommunitySearch.community_id == community_id)
        )
        return result.scalar_one_or_none()

    async def get_recent_posts(
        self, community_id: UUID, limit: int = 5
    ) -> list[PostSearch]:
        result = await self.db.execute(
            select(PostSearch)
            .where(PostSearch.community_id == community_id)
            .order_by(PostSearch.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    # --- Me ---

    async def get_user_search(self, user_id: UUID) -> UserSearch | None:
        result = await self.db.execute(
            select(UserSearch).where(UserSearch.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_user_stats(self, user_id: UUID) -> UserStats | None:
        result = await self.db.execute(
            select(UserStats).where(UserStats.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_active_bans(self, community_id: UUID) -> list[CommunityBanRecord]:
        result = await self.db.execute(
            select(CommunityBanRecord)
            .where(
                CommunityBanRecord.community_id == community_id,
                CommunityBanRecord.is_active.is_(True),
            )
            .order_by(CommunityBanRecord.banned_until.desc())
        )
        return list(result.scalars().all())
