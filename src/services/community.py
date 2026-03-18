from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.enums import CommunityRole, CommunityType
from src.core.utils import generate_slug
from src.repositories.community import CommunityRepository
from src.repositories.community_member import CommunityMemberRepository
from src.schemas.community import CommunityCreate, CommunityUpdate


class CommunityService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = CommunityRepository(db)  
        self.member_repo = CommunityMemberRepository(db)

    async def get_by_id(self, community_id: str):
        community_id_check = await self.repo.get_by_id(community_id)
        if not community_id_check:
            raise HTTPException(status_code=404, detail="id not found")
        
        return community_id_check

    async def get_by_slug(self, slug: str):
        community_slug_check = await self.repo.get_by_slug(slug)
        if not community_slug_check:
            raise HTTPException(status_code=404, detail="slug not found")
        
        return community_slug_check

    async def create_community(self, community: CommunityCreate, creator_id: str):
        slug = generate_slug(community.title)
        slug_check = await self.repo.get_by_slug(slug)
        if slug_check:
            raise HTTPException(status_code=400, detail="Title already taken")
        
        create_community_model = await self.repo.create_community(community, creator_id, slug)
        await self.member_repo.add_member(creator_id, create_community_model.id, role=CommunityRole.CREATOR)

        create_community_model.member_count = 1
        await self.db.commit()
        await self.db.refresh(create_community_model)
        return create_community_model

    async def get_all(self):
        all_communities = await self.repo.get_all()
        return all_communities
    
    async def get_all_community_members(self, community_id: str, requesting_user_id: str = None):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="community not found")
        

        if community.community_type == CommunityType.PRIVATE:
            member = await self.member_repo.get_member(requesting_user_id, community_id)
            if not member:
                raise HTTPException(status_code=403, detail="Not a member of this community")
        
        return await self.member_repo.get_all_members(community_id)

    async def update_community(self, community_id: str, update: CommunityUpdate, current_user_id: str):
        role_check = await self.member_repo.get_member(current_user_id, community_id)
        if not role_check:
            raise HTTPException(status_code=404, detail="not part of community so cant update")
        if role_check.role != CommunityRole.CREATOR:
            raise HTTPException(status_code=403, detail="only creator can update the community")
        
        if update.title:
            new_slug = generate_slug(update.title)
            slug_check = await self.repo.get_by_slug(new_slug)
            if slug_check and slug_check.id != community_id:
                raise HTTPException(status_code=400, detail="Title already Taken")
            update.slug = new_slug

        return await self.repo.update_community(community_id, update)

    async def delete_community(self, community_id: str, current_user_id: str):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="community not found")
        if community.creator_id != current_user_id:
            raise HTTPException(status_code=403, detail="only creator can delete community")
        
        return await self.repo.delete_community(community_id)

    async def join_community(self, community_id: str, user_id: str):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="community not found")
        
        member_check = await self.member_repo.get_member(user_id, community_id)
        if member_check:
            raise HTTPException(status_code=400, detail="user already part of community")
        
        await self.member_repo.add_member(user_id, community_id, role=CommunityRole.MEMBER)

        community.member_count += 1
        await self.db.commit()
        await self.db.refresh(community)

        return community

    async def leave_community(self, community_id: str, user_id: str):
        community = await self.repo.get_by_id(community_id)
        if not community:
            raise HTTPException(status_code=404, detail="community not found")
        
        member_check = await self.member_repo.get_member(user_id, community_id)
        if not member_check:
            raise HTTPException(status_code=400, detail="user not part of community")
        
        if community.creator_id == user_id:
            raise HTTPException(status_code=400, detail="Creator cannot leave. Transfer ownership or delete community.")
        
        await self.member_repo.delete_member(user_id, community_id)

    
        community.member_count -= 1
        await self.db.commit()
        await self.db.refresh(community)

        return community