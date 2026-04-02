import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.enums import CommunityRole
from ..models.community_member import CommunityMember


class CommunityMemberRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add(self, user_id: uuid.UUID, community_id: uuid.UUID, role: CommunityRole) -> CommunityMember:
        member = CommunityMember(user_id=user_id, community_id=community_id, role=role)
        self.db.add(member)
        await self.db.commit()
        await self.db.refresh(member)
        return member

    async def get(self, user_id: uuid.UUID, community_id: uuid.UUID) -> Optional[CommunityMember]:
        result = await self.db.execute(
            select(CommunityMember)
            .where(CommunityMember.user_id == user_id)
            .where(CommunityMember.community_id == community_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self, community_id: uuid.UUID) -> List[CommunityMember]:
        result = await self.db.execute(
            select(CommunityMember).where(CommunityMember.community_id == community_id)
        )
        return list(result.scalars().all())

    async def update_role(self, user_id: uuid.UUID, community_id: uuid.UUID, role: CommunityRole) -> Optional[CommunityMember]:
        member = await self.get(user_id, community_id)
        if not member:
            return None
        member.role = role
        await self.db.commit()
        await self.db.refresh(member)
        return member

    async def delete(self, user_id: uuid.UUID, community_id: uuid.UUID) -> bool:
        member = await self.get(user_id, community_id)
        if not member:
            return False
        await self.db.delete(member)
        await self.db.commit()
        return True
