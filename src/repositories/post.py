from datetime import datetime, timezone, timedelta
from typing import List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.enums import PostType
from src.models.post import Post
from src.schemas.post import PostCreate, PostUpdate

class PostRepository:
    def __init__(self, db: AsyncSession):
        self.db = db


    async def create_post(self, post: PostCreate, author_id: str, post_type: PostType) -> Post:
        post_model = Post(
            title = post.title,
            body = post.body,
            media_url = post.media_url,
            link_url = post.link_url,
            post_type = post_type,
            community_id = post.community_id,
            author_id = author_id,
        )

        self.db.add(post_model)
        await self.db.commit()
        await self.db.refresh(post_model)
        return post_model

    async def get_by_id(self, post_id: str) -> Optional[Post]:
        result = await self.db.execute(select(Post).where(Post.id == post_id))
        return result.scalar_one_or_none()

    async def get_by_community(self, community_id: str, skip: int = 0, limit: int = 20, sort: str = "hot") -> List[Post]:
        query = select(Post).where(Post.community_id == community_id)
        if sort == "new":
            query = query.order_by(Post.created_at.desc())
        elif sort == "top":
            query = query.order_by(Post.vote_score.desc(), Post.created_at.desc())
        else:
            query = query.order_by(Post.vote_score.desc(), Post.created_at.desc())
        result = await self.db.execute(query.offset(skip).limit(limit))
        return result.scalars().all()

    async def get_by_author(self, author_id: str, skip: int = 0, limit: int = 20) -> List[Post]:
        result = await self.db.execute(select(Post).where(Post.author_id == author_id).offset(skip).limit(limit))
        return result.scalars().all()


    async def update_post(self, post_id: str, update: PostUpdate) -> Optional[Post]:
        result = await self.db.execute(select(Post).where(Post.id == post_id))
        post = result.scalar_one_or_none()

        if not post:
            return None
        
        update_data = update.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(post, field, value)
        
        await self.db.commit()
        await self.db.refresh(post)
        return post
        

    async def delete_post(self, post_id: str) -> bool:
        result = await self.db.execute(select(Post).where(Post.id == post_id))
        post = result.scalar_one_or_none()

        if not post:
            return False
        
        await self.db.delete(post)
        await self.db.commit()
        return True

    async def get_all(self, skip: int = 0, limit: int = 20) -> List[Post]:
        result = await self.db.execute(select(Post).offset(skip).limit(limit))
        return result.scalars().all()
    
    async def get_posts_this_week_count(self, community_id: str) -> int:
        one_week_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
        result = await self.db.execute(
            select(func.count())
            .select_from(Post)
            .where(Post.community_id == community_id)
            .where(Post.created_at >= one_week_ago)
        )
        
        return result.scalar()


    async def get_avg_comments_per_post(self, community_id: str) -> float:
        result = await self.db.execute(
            select(func.avg(Post.comment_count))
            .select_from(Post)
            .where(Post.community_id == community_id)
        )

        return result.scalar() or 0.0

    async def get_avg_vote_score(self, community_id: str) -> float:
        result = await self.db.execute(
            select(func.avg(Post.vote_score))
            .select_from(Post)
            .where(Post.community_id == community_id)
        )

        return result.scalar() or 0.0
    
    async def search(self, query: str, skip: int, limit: int) -> List[Post]:
        result = await self.db.execute(
            select(Post)
            .where(or_(func.lower(Post.title).like(f"%{query.lower()}%"), func.lower(Post.body).like(f"%{query.lower()}%")))
            .where(Post.is_removed == False)
            .offset(skip).limit(limit)
        )

        return result.scalars().all()

    async def get_total_count(self) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Post).where(Post.is_removed == False)
        )
        return result.scalar()

    async def get_removed_count(self) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Post).where(Post.is_removed == True)
        )
        return result.scalar()

    async def get_removed_count_by_community(self, community_id: str) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Post)
            .where(Post.community_id == community_id)
            .where(Post.is_removed == True)
        )
        return result.scalar()

    async def get_top_posts_by_community(self, community_id: str, limit: int = 5) -> List[Post]:
        result = await self.db.execute(
            select(Post)
            .where(Post.community_id == community_id)
            .where(Post.is_removed == False)
            .order_by(Post.vote_score.desc())
            .limit(limit)
        )
        return result.scalars().all()
    

    async def get_by_author_count(self, author_id: str) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Post)
            .where(Post.author_id == author_id)
            .where(Post.is_removed == False)
        )
        return result.scalar()