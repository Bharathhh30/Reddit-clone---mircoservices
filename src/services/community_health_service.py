

from src.repositories.community_member import CommunityMemberRepository
from src.repositories.post import PostRepository
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.community import CommunityRepository



MAX_POSTS_PER_WEEK = 10
MAX_AVG_COMMENTS = 5
MAX_MEMBER_COUNT = 1000
MAX_AVG_VOTE_SCORE = 10
MAX_NEW_MEMBERS = 50

class CommunityHealthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.community_member_repo = CommunityMemberRepository(db)
        self.community_repo = CommunityRepository(db)
        self.post_repo = PostRepository(db)

    async def calculate_and_update_all(self) -> None:

        communities  = await self.community_repo.get_all()
        

        for community in communities:

            if community.post_count == 0:
                await self.community_repo.update_health_score(community.id, -1)
                continue

            post_frequency_score = min(await self.post_repo.get_posts_this_week_count(community.id) / MAX_POSTS_PER_WEEK, 1.0)
            engagement_score = min(await self.post_repo.get_avg_comments_per_post(community.id) / MAX_AVG_COMMENTS, 1.0)
            member_count_score = min(community.member_count / MAX_MEMBER_COUNT, 1.0)
            vote_positivity_score = min(await self.post_repo.get_avg_vote_score(community.id) / MAX_AVG_VOTE_SCORE, 1.0)
            member_growth_score = min(await self.community_member_repo.get_new_members_this_week_count(community.id) / MAX_NEW_MEMBERS, 1.0)

            score = ((post_frequency_score * 0.30) + 
                (engagement_score * 0.30) + 
                (member_count_score * 0.20) + 
                (vote_positivity_score * 0.10) + 
                (member_growth_score * 0.10))
            
            await self.community_repo.update_health_score(community.id, score)