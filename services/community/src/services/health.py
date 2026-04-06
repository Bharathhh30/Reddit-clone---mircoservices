"""Community health-score calculation.

Fetches post stats from the content service, combines with local member data,
and updates each community's health_score column.
"""

import logging
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.community import CommunityRepository
from ..repositories.community_member import CommunityMemberRepository
from ..core.config import settings

logger = logging.getLogger(__name__)

MAX_POSTS_PER_WEEK = 10
MAX_AVG_COMMENTS = 5
MAX_MEMBER_COUNT = 1000
MAX_AVG_VOTE_SCORE = 10
MAX_NEW_MEMBERS = 50


class CommunityHealthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.community_repo = CommunityRepository(db)
        self.member_repo = CommunityMemberRepository(db)

    async def calculate_and_update_all(self) -> int:
        """Recalculate health scores for every active community. Returns count updated."""
        communities = await self.community_repo.get_all()
        updated = 0

        async with httpx.AsyncClient(
            base_url=settings.CONTENT_SERVICE_URL, timeout=10
        ) as client:
            for community in communities:
                try:
                    score = await self._calculate_score(client, community)
                    await self.community_repo.update_health_score(community.id, score)
                    updated += 1
                except Exception:
                    logger.exception("Health score failed for community %s", community.id)

        return updated

    async def _calculate_score(self, client: httpx.AsyncClient, community) -> float:
        if community.post_count == 0:
            return -1.0

        # Fetch post stats from content service
        resp = await client.get(f"/v1/posts/community/{community.id}/stats")
        resp.raise_for_status()
        stats = resp.json()

        post_frequency = min(stats["posts_this_week"] / MAX_POSTS_PER_WEEK, 1.0)
        engagement = min(stats["avg_comments"] / MAX_AVG_COMMENTS, 1.0)
        member_count = min(community.member_count / MAX_MEMBER_COUNT, 1.0)
        vote_positivity = min(stats["avg_vote_score"] / MAX_AVG_VOTE_SCORE, 1.0)

        new_members = await self.member_repo.get_new_members_this_week_count(community.id)
        growth = min(new_members / MAX_NEW_MEMBERS, 1.0)

        score = (
            post_frequency * 0.30
            + engagement * 0.30
            + member_count * 0.20
            + vote_positivity * 0.10
            + growth * 0.10
        )
        return round(score, 4)
