from typing import List

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.connection_manager import manager
from src.core.enums import CommunityRole, PostType
from src.models.post import Post
from src.repositories.community import CommunityRepository
from src.repositories.community_member import CommunityMemberRepository
from src.repositories.post import PostRepository 
from src.repositories.user import UserRepository
from src.schemas.post import PostCreate, PostUpdate

class PostService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.post_repo = PostRepository(db)
        self.community_repo = CommunityRepository(db)
        self.member_repo = CommunityMemberRepository(db)
        self.user_repo = UserRepository(db)


    async def create_post(self, post: PostCreate, author_id: str) -> Post:
        community = await self.community_repo.get_by_id(post.community_id)
        if not community:
            raise HTTPException(status_code=404, detail="community not found")
        
        if not community.is_active:
            raise HTTPException(status_code=400, detail='community is not active so cant post')
        
        member = await self.member_repo.get_member(author_id, post.community_id)
        if not member:
            raise HTTPException(status_code=403, detail="member is not part of community")
        
        if member.role == CommunityRole.MEMBER:
            user  = await self.user_repo.get_by_id(author_id)
            if user.karma < community.karma_threshold:
                raise HTTPException(status_code=403, detail="Karma threshold not met")
        
        if post.link_url:
            post_type = PostType.LINK
        elif post.media_url:
            post_type = PostType.IMAGE
        else:
            post_type = PostType.TEXT

        post = await self.post_repo.create_post(post, author_id, post_type)
        community.post_count += 1

        await self.db.commit()
        await self.db.refresh(community)
        await self.db.refresh(post)

        message = {
            "event_type": "new_post",
            "data": {
                "id": post.id,
                "title": post.title,
                "community_id": post.community_id,
                "post_id": post.id,
                "author_id": author_id,
                "post_type": post.post_type.value
            }
        }
        
        await manager.broadcast_community(post.community_id, message)
        return post

    async def get_by_id(self, post_id: str) -> Post:
        post = await self.post_repo.get_by_id(post_id)
        if not post:
            raise HTTPException(status_code=404, detail="post not found")
        
        return post

    async def get_by_community(self, community_id: str, skip: int, limit: int, sort: str = "hot") -> List[Post]:
        community_check = await self.community_repo.get_by_id(community_id)
        if not community_check:
            raise HTTPException(status_code=404, detail="community not found")
        if sort not in ("hot", "new", "top"):
            sort = "hot"
        community = await self.post_repo.get_by_community(community_id, skip, limit, sort)
        return community

    async def get_by_author(self, author_id: str, skip: int, limit: int) -> List[Post]:
        author_posts = await self.post_repo.get_by_author(author_id, skip, limit)
        if not author_posts:
            return []
        return author_posts

    async def get_all(self, skip: int, limit: int) -> List[Post]:
        posts = await self.post_repo.get_all(skip, limit)
        return posts

    async def update_post(self, post_id: str, update: PostUpdate, current_user_id: str) -> Post:
        post = await self.post_repo.get_by_id(post_id)
        if not post:
            raise HTTPException(status_code=404, detail="post not found")
        
        if post.author_id != current_user_id:
            raise HTTPException(status_code=403, detail="unauthorized user")
        
        if "link_url" in update.model_dump(exclude_unset=True) or "media_url" in update.model_dump(exclude_unset=True):
            new_link_url = update.link_url or post.link_url
            new_media_url = update.media_url or post.media_url
            
            if new_link_url:
                update.post_type = PostType.LINK
            elif new_media_url:
                update.post_type = PostType.IMAGE
            else:
                update.post_type = PostType.TEXT
            
        return await self.post_repo.update_post(post_id, update)

    async def delete_post(self, post_id: str, current_user_id: str) -> bool:

        post = await self.post_repo.get_by_id(post_id)

        if not post:
            raise HTTPException(status_code=404, detail="post not found")
        
        member = await self.member_repo.get_member(current_user_id, post.community_id)

        if not member:
            raise HTTPException(status_code=403, detail="not a member")
        
        
        
        if member.role not in [CommunityRole.CREATOR, CommunityRole.MODERATOR] or post.author_id != current_user_id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this post")

        await self.post_repo.delete_post(post_id)
        community = await self.community_repo.get_by_id(post.community_id)
        community.post_count -= 1

        await self.db.commit()
        await self.db.refresh(community)
        return True

