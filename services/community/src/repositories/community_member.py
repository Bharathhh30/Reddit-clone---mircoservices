import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import func as sa_func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.enums import CommunityRole, MemberStatus
from ..models.community_member import CommunityMember


class CommunityMemberRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def add(self, user_id, community_id, role: CommunityRole, username: str = "", avatar_url: str = "", status: MemberStatus = MemberStatus.ACTIVE) -> CommunityMember:
        member = CommunityMember(user_id=user_id, community_id=community_id, role=role, username=username or None, avatar_url=avatar_url or None, status=status)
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

    async def get_active(self, user_id: uuid.UUID, community_id: uuid.UUID) -> Optional[CommunityMember]:
        result = await self.db.execute(
            select(CommunityMember)
            .where(CommunityMember.user_id == user_id)
            .where(CommunityMember.community_id == community_id)
            .where(CommunityMember.status == MemberStatus.ACTIVE)
        )
        return result.scalar_one_or_none()

    async def get_all(self, community_id: uuid.UUID) -> List[CommunityMember]:
        result = await self.db.execute(
            select(CommunityMember)
            .where(CommunityMember.community_id == community_id)
            .where(CommunityMember.status == MemberStatus.ACTIVE)
        )
        return list(result.scalars().all())

    async def get_pending(self, community_id: uuid.UUID) -> List[CommunityMember]:
        result = await self.db.execute(
            select(CommunityMember)
            .where(CommunityMember.community_id == community_id)
            .where(CommunityMember.status == MemberStatus.PENDING)
        )
        return list(result.scalars().all())

    async def update_status(self, user_id: uuid.UUID, community_id: uuid.UUID, status: MemberStatus) -> Optional[CommunityMember]:
        member = await self.get(user_id, community_id)
        if not member:
            return None
        member.status = status
        await self.db.commit()
        await self.db.refresh(member)
        return member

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

    async def get_new_members_this_week_count(self, community_id: uuid.UUID) -> int:
        one_week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        result = await self.db.execute(
            select(sa_func.count())
            .select_from(CommunityMember)
            .where(
                CommunityMember.community_id == community_id,
                CommunityMember.status == MemberStatus.ACTIVE,
                CommunityMember.joined_at >= one_week_ago,
            )
        )
        return result.scalar() or 0

    async def get_by_user(self, user_id: uuid.UUID) -> List[CommunityMember]:
        result = await self.db.execute(
            select(CommunityMember)
            .where(CommunityMember.user_id == user_id)
            .where(CommunityMember.status == MemberStatus.ACTIVE)
        )
        return list(result.scalars().all())

    async def update_avatar(self, user_id: uuid.UUID, avatar_url: str | None) -> None:
        stmt = (
            update(CommunityMember)
            .where(CommunityMember.user_id == user_id)
            .values(avatar_url=avatar_url)
        )
        await self.db.execute(stmt)
        await self.db.commit()
