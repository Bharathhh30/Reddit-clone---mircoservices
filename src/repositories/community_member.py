from typing import List, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.enums import CommunityRole
from src.models.community_member import CommunityMember

class CommunityMemberRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_member(self, user_id: str, community_id: str, role: CommunityRole) -> CommunityMember:
        community_member_model = CommunityMember(
            user_id = user_id,
            community_id = community_id,
            role = role
        )

        self.db.add(community_member_model)
        await self.db.commit()
        await self.db.refresh(community_member_model)
        return community_member_model

    async def get_member(self, user_id: str, community_id: str) -> Optional[CommunityMember]:
        result = await self.db.execute(select(CommunityMember).where(CommunityMember.user_id == user_id).where(CommunityMember.community_id == community_id))
        return result.scalar_one_or_none()

    async def get_all_members(self, community_id: str) -> List[CommunityMember]:
        result = await self.db.execute(select(CommunityMember).where(CommunityMember.community_id == community_id))
        return result.scalars().all()

    async def update_member_role(self, user_id: str, community_id: str, role: CommunityRole) -> Optional[CommunityMember]:
        result = await self.db.execute(select(CommunityMember).where(CommunityMember.community_id == community_id).where(CommunityMember.user_id == user_id))
        member = result.scalar_one_or_none()

        if not member:
            return None
        
        setattr(member, "role", role)

        await self.db.commit()
        await self.db.refresh(member)
        return member

    async def delete_member(self, user_id: str, community_id: str) -> bool:
        result = await self.db.execute(select(CommunityMember).where(CommunityMember.community_id == community_id).where(CommunityMember.user_id == user_id))
        member = result.scalar_one_or_none()

        if not member:
            return False
        
        await self.db.delete(member)
        await self.db.commit()
        return True
    
    async def get_new_members_this_week_count(self, community_id: str) -> int:
        one_week_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
        result = await self.db.execute(
            select(func.count())
            .select_from(CommunityMember)
            .where(CommunityMember.community_id == community_id)
            .where(CommunityMember.joined_at >= one_week_ago)
        )
        return result.scalar()

    async def get_communities_joined_count(self, user_id: str) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(CommunityMember)
            .where(CommunityMember.user_id == user_id)
        )
        return result.scalar()