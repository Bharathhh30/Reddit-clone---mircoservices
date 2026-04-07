import uuid
from typing import List, Optional

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.community import Community
from ..schemas.community import CommunityCreate, CommunityUpdate


class CommunityRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: CommunityCreate, creator_id: uuid.UUID, slug: str) -> Community:
        community = Community(
            title=data.title,
            slug=slug,
            description=data.description,
            rules=data.rules,
            creator_id=creator_id,
            avatar_url=data.avatar_url,
            community_type=data.community_type,
            karma_threshold=data.karma_threshold,
        )
        self.db.add(community)
        await self.db.commit()
        await self.db.refresh(community)
        return community

    async def get_by_id(self, community_id: uuid.UUID) -> Optional[Community]:
        result = await self.db.execute(
            select(Community).where(Community.id == community_id)
        )
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Optional[Community]:
        result = await self.db.execute(
            select(Community).where(Community.slug == slug)
        )
        return result.scalar_one_or_none()

    async def get_all(self) -> List[Community]:
        result = await self.db.execute(select(Community).where(Community.is_active == True))
        return list(result.scalars().all())

    async def update(self, community_id: uuid.UUID, data: CommunityUpdate) -> Optional[Community]:
        update_data = data.model_dump(exclude_unset=True)
        await self.db.execute(
            update(Community).where(Community.id == community_id).values(**update_data)
        )
        await self.db.commit()
        return await self.get_by_id(community_id)

    async def delete(self, community_id: uuid.UUID) -> bool:
        community = await self.get_by_id(community_id)
        if not community:
            return False
        await self.db.delete(community)
        await self.db.commit()
        return True

    async def search(self, query: str, skip: int, limit: int) -> List[Community]:
        result = await self.db.execute(
            select(Community)
            .where(
                or_(
                    func.lower(Community.title).like(f"%{query.lower()}%"),
                    func.lower(Community.description).like(f"%{query.lower()}%"),
                )
            )
            .where(Community.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_private_community_ids(self) -> List[uuid.UUID]:
        """Return IDs of all private communities."""
        from ..core.enums import CommunityType
        result = await self.db.execute(
            select(Community.id).where(Community.community_type == CommunityType.PRIVATE)
        )
        return list(result.scalars().all())

    async def update_health_score(self, community_id: uuid.UUID, score: float) -> None:
        await self.db.execute(
            update(Community).where(Community.id == community_id).values(health_score=score)
        )
        await self.db.commit()
