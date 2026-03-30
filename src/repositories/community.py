from typing import List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.community import Community
from src.schemas.community import CommunityCreate, CommunityUpdate

class CommunityRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_community(self, community: CommunityCreate, user_id: str, slug: str) -> Community:
        community_model = Community(
            title = community.title,
            slug = slug,
            description = community.description,
            rules = community.rules,
            creator_id = user_id,
            avatar_url = community.avatar_url,
            community_type = community.community_type,
            karma_threshold = community.karma_threshold
        )
        
        self.db.add(community_model)
        await self.db.commit()
        await self.db.refresh(community_model)
        return community_model

    async def get_by_id(self, community_id: str) -> Optional[Community]:
        result = await self.db.execute(select(Community).where(Community.id == community_id))
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Community]:
        result = await self.db.execute(select(Community).where(Community.slug == slug))
        return result.scalar_one_or_none()

    async def get_all(self) -> List[Community]:
        result = await self.db.execute(select(Community))
        return result.scalars().all()

    async def update_community(self, community_id: str, update: CommunityUpdate) -> Optional[Community]:
        result = await self.db.execute(select(Community).where(Community.id == community_id))
        community = result.scalar_one_or_none()
        if not community:
            return None
        
        update_data = update.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(community, field, value)
        
        await self.db.commit()
        await self.db.refresh(community)
        return community


    async def delete_community(self, community_id: str) -> bool:
        result = await self.db.execute(select(Community).where(Community.id == community_id))
        community = result.scalar_one_or_none()

        if not community:
            return False
        
        await self.db.delete(community)
        await self.db.commit()
        return True
 
    async def update_health_score(self, community_id: str, score: float) -> Optional[Community]:
        result = await self.db.execute(select(Community).where(Community.id == community_id))
        community = result.scalar_one_or_none()

        if not community:
            return None
        
        setattr(community, "health_score", score)
        await self.db.commit()
        await self.db.refresh(community)
        return community
    

    async def search(self, query: str, skip: int, limit: int) -> List[Community]:
        result = await self.db.execute(
            select(Community)
            .where(or_(func.lower(Community.title).like(f"%{query.lower()}%"), func.lower(Community.description).like(f"%{query.lower()}%")))
            .where(Community.is_active == True)
            .offset(skip).limit(limit)
        )

        return result.scalars().all()

    async def get_total_count(self) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Community).where(Community.is_active == True)
        )
        return result.scalar()

    async def get_health_score_summary(self) -> dict:
        result = await self.db.execute(
            select(
                func.avg(Community.health_score),
                func.min(Community.health_score),
                func.max(Community.health_score),
            ).where(Community.health_score.isnot(None))
        )
        row = result.one()
        return {
            "avg": round(row[0] or 0.0, 4),
            "min": round(row[1] or 0.0, 4),
            "max": round(row[2] or 0.0, 4),
        }