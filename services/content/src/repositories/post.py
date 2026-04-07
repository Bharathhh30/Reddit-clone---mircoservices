import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, update, func
from ..models.post import Post


class PostRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Post:
        post = Post(**kwargs)
        self.db.add(post)
        await self.db.flush()
        await self.db.refresh(post)
        return post

    async def get_by_id(self, post_id: uuid.UUID) -> Optional[Post]:
        result = await self.db.execute(select(Post).where(Post.id == post_id))
        return result.scalar_one_or_none()

    async def list_by_community(
        self, community_id: uuid.UUID, limit: int = 20, offset: int = 0, sort: str = "hot"
    ) -> List[Post]:
        query = (
            select(Post)
            .where(Post.community_id == community_id, Post.is_removed == False, Post.is_deleted == False)
        )

        if sort == "new":
            query = query.order_by(desc(Post.created_at))
        elif sort == "top":
            query = query.order_by(desc(Post.vote_score), desc(Post.created_at))
        else:  # hot (default)
            query = query.order_by(desc(Post.vote_score), desc(Post.created_at))

        result = await self.db.execute(query.limit(limit).offset(offset))
        return list(result.scalars().all())

    async def list_by_author(
        self, author_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> List[Post]:
        result = await self.db.execute(
            select(Post)
            .where(Post.author_id == author_id, Post.is_removed == False, Post.is_deleted == False)
            .order_by(desc(Post.created_at))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def list_feed(
        self,
        limit: int = 20,
        offset: int = 0,
        sort: str = "hot",
        community_ids: Optional[List[uuid.UUID]] = None,
    ) -> List[Post]:
        query = select(Post).where(Post.is_removed == False, Post.is_deleted == False)

        if community_ids is not None:
            query = query.where(Post.community_id.in_(community_ids))

        if sort == "new":
            query = query.order_by(desc(Post.created_at))
        elif sort == "top":
            query = query.order_by(desc(Post.vote_score), desc(Post.created_at))
        else:  # hot (default)
            query = query.order_by(desc(Post.vote_score), desc(Post.created_at))

        result = await self.db.execute(query.limit(limit).offset(offset))
        return list(result.scalars().all())

    async def list_removed_by_community(
        self, community_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> List[Post]:
        result = await self.db.execute(
            select(Post)
            .where(Post.community_id == community_id, Post.is_removed == True, Post.is_deleted == False)
            .order_by(desc(Post.updated_at))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def update(self, post: Post, **kwargs) -> Post:
        for key, value in kwargs.items():
            setattr(post, key, value)
        await self.db.flush()
        await self.db.refresh(post)
        return post

    async def delete(self, post: Post) -> None:
        await self.db.delete(post)
        await self.db.flush()

    async def increment_comment_count(self, post_id: uuid.UUID) -> None:
        post = await self.get_by_id(post_id)
        if post:
            post.comment_count += 1
            await self.db.flush()

    async def decrement_comment_count(self, post_id: uuid.UUID) -> None:
        post = await self.get_by_id(post_id)
        if post and post.comment_count > 0:
            post.comment_count -= 1
            await self.db.flush()

    async def update_author_avatar(
        self, author_id: uuid.UUID, avatar_url: str | None, username: str | None = None
    ) -> None:
        values: dict = {"author_avatar_url": avatar_url}
        if username is not None:
            values["author_username"] = username
        await self.db.execute(
            update(Post).where(Post.author_id == author_id).values(**values)
        )
        await self.db.flush()

    async def get_community_stats(self, community_id: uuid.UUID) -> dict:
        """Return health-score inputs for a single community."""
        one_week_ago = datetime.now(timezone.utc) - timedelta(days=7)

        # posts created this week
        r = await self.db.execute(
            select(func.count())
            .select_from(Post)
            .where(Post.community_id == community_id, Post.is_removed == False, Post.is_deleted == False, Post.created_at >= one_week_ago)
        )
        posts_this_week = r.scalar() or 0

        # average comments per post
        r = await self.db.execute(
            select(func.coalesce(func.avg(Post.comment_count), 0))
            .select_from(Post)
            .where(Post.community_id == community_id, Post.is_removed == False)
        )
        avg_comments = float(r.scalar() or 0)

        # average vote score
        r = await self.db.execute(
            select(func.coalesce(func.avg(Post.vote_score), 0))
            .select_from(Post)
            .where(Post.community_id == community_id, Post.is_removed == False)
        )
        avg_vote_score = float(r.scalar() or 0)

        # total post count
        r = await self.db.execute(
            select(func.count())
            .select_from(Post)
            .where(Post.community_id == community_id, Post.is_removed == False)
        )
        total_posts = r.scalar() or 0

        return {
            "posts_this_week": posts_this_week,
            "avg_comments": avg_comments,
            "avg_vote_score": avg_vote_score,
            "total_posts": total_posts,
        }
