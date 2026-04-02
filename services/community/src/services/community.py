import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.enums import CommunityRole, CommunityType
from ..core.utils import generate_slug
from ..core.rabbitmq import publish_community_created, publish_community_updated, publish_member_banned, publish_member_unbanned, publish_member_joined, publish_member_left
from ..repositories.community import CommunityRepository
from ..repositories.community_member import CommunityMemberRepository
from ..repositories.community_ban import CommunityBanRepository
from ..schemas.community import CommunityCreate, CommunityUpdate


class CommunityService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = CommunityRepository(db)
        self.member_repo = CommunityMemberRepository(db)
        self.ban_repo = CommunityBanRepository(db)

    async def get_by_id(self, community_id: uuid.UUID):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")
        return community

    async def get_by_slug(self, slug: str):
        community = await self.repo.get_by_slug(slug)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")
        return community

    async def get_all(self) -> List:
        return await self.repo.get_all()

    async def create_community(self, data: CommunityCreate, creator_id: uuid.UUID):
        slug = generate_slug(data.title)
        if await self.repo.get_by_slug(slug):
            raise HTTPException(status_code=400, detail="Title already taken")

        community = await self.repo.create(data, creator_id, slug)
        await self.member_repo.add(creator_id, community.id, role=CommunityRole.CREATOR)

        community.member_count = 1
        await self.db.commit()
        await self.db.refresh(community)

        await publish_community_created(
            community_id=str(community.id),
            name=community.title,
            slug=community.slug,
            description=community.description,
            community_type=community.community_type.value,
            creator_id=str(creator_id),
            created_at=community.created_at.isoformat(),
        )
        return community

    async def update_community(self, community_id: uuid.UUID, data: CommunityUpdate, current_user_id: uuid.UUID):
        member = await self.member_repo.get(current_user_id, community_id)
        if not member:
            raise HTTPException(status_code=403, detail="Not a member of this community")
        if member.role != CommunityRole.CREATOR:
            raise HTTPException(status_code=403, detail="Only the creator can update the community")

        if data.title:
            new_slug = generate_slug(data.title)
            existing = await self.repo.get_by_slug(new_slug)
            if existing and existing.id != community_id:
                raise HTTPException(status_code=400, detail="Title already taken")
            data.slug = new_slug

        updated = await self.repo.update(community_id, data)
        if updated:
            await publish_community_updated(
                community_id=str(updated.id),
                name=updated.title,
                slug=updated.slug,
                description=updated.description,
                updated_at=updated.updated_at.isoformat(),
            )
        return updated

    async def delete_community(self, community_id: uuid.UUID, current_user_id: uuid.UUID):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")
        if community.creator_id != current_user_id:
            raise HTTPException(status_code=403, detail="Only the creator can delete the community")
        return await self.repo.delete(community_id)

    async def join_community(self, community_id: uuid.UUID, user_id: uuid.UUID):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")
        if await self.member_repo.get(user_id, community_id):
            raise HTTPException(status_code=400, detail="Already a member")

        active_ban = await self.ban_repo.get_active_ban(user_id, community_id)
        if active_ban:
            raise HTTPException(
                status_code=403,
                detail=f"You are not allowed to join this community until {active_ban.banned_until.isoformat()}",
            )

        await self.member_repo.add(user_id, community_id, role=CommunityRole.MEMBER)
        community.member_count += 1
        await self.db.commit()
        await self.db.refresh(community)
        await publish_member_joined(
            community_id=str(community_id),
            user_id=str(user_id),
        )
        return community

    async def leave_community(self, community_id: uuid.UUID, user_id: uuid.UUID):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")

        member = await self.member_repo.get(user_id, community_id)
        if not member:
            raise HTTPException(status_code=400, detail="Not a member")
        if community.creator_id == user_id:
            raise HTTPException(status_code=400, detail="Creator cannot leave. Transfer ownership or delete the community.")

        await self.member_repo.delete(user_id, community_id)
        community.member_count -= 1
        await self.db.commit()
        await self.db.refresh(community)
        await publish_member_left(
            community_id=str(community_id),
            user_id=str(user_id),
        )
        return community

    async def update_member_role(self, community_id: uuid.UUID, target_user_id: uuid.UUID, role: CommunityRole, current_user_id: uuid.UUID):
        member = await self.member_repo.get(current_user_id, community_id)
        if not member or member.role != CommunityRole.CREATOR:
            raise HTTPException(status_code=403, detail="Only the creator can update member roles")
        if target_user_id == current_user_id:
            raise HTTPException(status_code=400, detail="Creator cannot change their own role")
        target = await self.member_repo.get(target_user_id, community_id)
        if not target:
            raise HTTPException(status_code=404, detail="Member not found")
        if role == CommunityRole.CREATOR:
            raise HTTPException(status_code=400, detail="Cannot assign CREATOR role")
        return await self.member_repo.update_role(target_user_id, community_id, role)

    def _check_can_act_on_target(self, actor_role: CommunityRole, target_role: CommunityRole) -> None:
        """Creator can act on anyone except themselves. Moderator can only act on regular members."""
        if target_role == CommunityRole.CREATOR:
            raise HTTPException(status_code=403, detail="Cannot act on the community creator")
        if actor_role == CommunityRole.MODERATOR and target_role == CommunityRole.MODERATOR:
            raise HTTPException(status_code=403, detail="Moderators cannot act on other moderators")

    async def remove_member(self, community_id: uuid.UUID, target_user_id: uuid.UUID, current_user_id: uuid.UUID):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")

        actor = await self.member_repo.get(current_user_id, community_id)
        if not actor or actor.role not in (CommunityRole.CREATOR):
            raise HTTPException(status_code=403, detail="Only creator can remove members")

        target = await self.member_repo.get(target_user_id, community_id)
        if not target:
            raise HTTPException(status_code=404, detail="Member not found")

        self._check_can_act_on_target(actor.role, target.role)

        await self.member_repo.delete(target_user_id, community_id)
        # Permanently ban removed user from rejoining (3650 days)
        permanent_until = datetime.now(timezone.utc) + timedelta(days=3650)
        await self.ban_repo.create(target_user_id, community_id, current_user_id, permanent_until, reason="Removed from community")
        community.member_count -= 1
        await self.db.commit()
        await publish_member_left(
            community_id=str(community_id),
            user_id=str(target_user_id),
        )
        await publish_member_banned(
            community_id=str(community_id),
            user_id=str(target_user_id),
            banned_by=str(current_user_id),
            reason="Removed from community",
            banned_until=permanent_until.isoformat(),
        )
        await self.db.refresh(community)
        return {"message": f"User {target_user_id} has been removed from the community", "community": community}

    async def ban_member(
        self,
        community_id: uuid.UUID,
        target_user_id: uuid.UUID,
        current_user_id: uuid.UUID,
        reason: Optional[str] = None,
    ):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")

        actor = await self.member_repo.get(current_user_id, community_id)
        if not actor or actor.role not in (CommunityRole.CREATOR, CommunityRole.MODERATOR):
            raise HTTPException(status_code=403, detail="Only creator or moderator can ban members")

        target = await self.member_repo.get(target_user_id, community_id)
        if not target:
            raise HTTPException(status_code=404, detail="Member not found in community")

        self._check_can_act_on_target(actor.role, target.role)

        if await self.ban_repo.get_active_ban(target_user_id, community_id):
            raise HTTPException(status_code=400, detail="User is already banned")

        banned_until = datetime.now(timezone.utc) + timedelta(days=7)
        ban = await self.ban_repo.create(target_user_id, community_id, current_user_id, banned_until, reason)
        await publish_member_banned(
            community_id=str(community_id),
            user_id=str(target_user_id),
            banned_by=str(current_user_id),
            reason=reason,
            banned_until=banned_until.isoformat(),
        )
        return ban

    async def unban_member(
        self,
        community_id: uuid.UUID,
        target_user_id: uuid.UUID,
        current_user_id: uuid.UUID,
    ):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")

        actor = await self.member_repo.get(current_user_id, community_id)
        if not actor or actor.role not in (CommunityRole.CREATOR, CommunityRole.MODERATOR):
            raise HTTPException(status_code=403, detail="Only creator or moderator can unban members")

        removed = await self.ban_repo.delete(target_user_id, community_id)
        if not removed:
            raise HTTPException(status_code=404, detail="No active ban found for this user")
        await publish_member_unbanned(
            community_id=str(community_id),
            user_id=str(target_user_id),
        )

    async def get_ban_status(self, community_id: uuid.UUID, user_id: uuid.UUID):
        """Called by Post/Comment/Vote services to check if a user is banned."""
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")
        ban = await self.ban_repo.get_active_ban(user_id, community_id)
        return {"is_banned": ban is not None, "ban": ban}

    async def get_all_members(self, community_id: uuid.UUID, requesting_user_id: uuid.UUID):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="Community not found")

        if community.community_type == CommunityType.PRIVATE:
            member = await self.member_repo.get(requesting_user_id, community_id)
            if not member:
                raise HTTPException(status_code=403, detail="Not a member of this private community")

        return await self.member_repo.get_all(community_id)

    async def get_member(self, community_id: uuid.UUID, user_id: uuid.UUID):
        """Service-to-service: check if a user is a member. Returns member or None."""
        return await self.member_repo.get(user_id, community_id)
