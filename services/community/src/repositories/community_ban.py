import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.community_ban import CommunityBan


class CommunityBanRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        user_id: uuid.UUID,
        community_id: uuid.UUID,
        banned_by: uuid.UUID,
        banned_until: datetime,
        reason: Optional[str] = None,
        username: Optional[str] = None,
    ) -> CommunityBan:
        ban = CommunityBan(
            user_id=user_id,
            community_id=community_id,
            banned_by=banned_by,
            banned_until=banned_until,
            reason=reason,
            username=username,
        )
        self.db.add(ban)
        await self.db.commit()
        await self.db.refresh(ban)
        return ban

    async def get_active_ban(self, user_id: uuid.UUID, community_id: uuid.UUID) -> Optional[CommunityBan]:
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(CommunityBan).where(
                and_(
                    CommunityBan.user_id == user_id,
                    CommunityBan.community_id == community_id,
                    CommunityBan.banned_until > now,
                    CommunityBan.revoked_at.is_(None),
                )
            ).order_by(CommunityBan.banned_until.desc())
        )
        return result.scalars().first()

    async def delete(self, user_id: uuid.UUID, community_id: uuid.UUID) -> bool:
        ban = await self.get_active_ban(user_id, community_id)
        if not ban:
            return False
        ban.revoked_at = datetime.now(timezone.utc)
        await self.db.commit()
        return True

    async def get_all_active_bans(self, community_id: uuid.UUID) -> list[CommunityBan]:
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(CommunityBan).where(
                and_(
                    CommunityBan.community_id == community_id,
                    CommunityBan.banned_until > now,
                    CommunityBan.revoked_at.is_(None),
                    ~CommunityBan.reason.like("[REMOVED]%"),
                )
            ).order_by(CommunityBan.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_ban_count(self, user_id: uuid.UUID, community_id: uuid.UUID) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(CommunityBan).where(
                and_(
                    CommunityBan.user_id == user_id,
                    CommunityBan.community_id == community_id,
                )
            )
        )
        return result.scalar()
