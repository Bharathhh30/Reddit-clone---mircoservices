import uuid
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, update
from ..models.comment import Comment


class CommentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, **kwargs) -> Comment:
        comment = Comment(**kwargs)
        self.db.add(comment)
        await self.db.flush()
        await self.db.refresh(comment)
        return comment

    async def get_by_id(self, comment_id: uuid.UUID) -> Optional[Comment]:
        result = await self.db.execute(
            select(Comment).where(Comment.id == comment_id)
        )
        return result.scalar_one_or_none()

    async def list_by_post(self, post_id: uuid.UUID) -> List[Comment]:
        result = await self.db.execute(
            select(Comment)
            .where(Comment.post_id == post_id)
            .order_by(Comment.path)
        )
        return list(result.scalars().all())

    async def update(self, comment: Comment, **kwargs) -> Comment:
        for key, value in kwargs.items():
            setattr(comment, key, value)
        await self.db.flush()
        await self.db.refresh(comment)
        return comment

    async def soft_delete(self, comment: Comment) -> Comment:
        comment.is_deleted = True
        comment.content = "[deleted]"
        comment.author_id = None
        comment.author_username = None
        comment.author_avatar_url = None
        await self.db.flush()
        await self.db.refresh(comment)
        return comment

    async def list_by_author(
        self, author_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> List[Comment]:
        result = await self.db.execute(
            select(Comment)
            .where(Comment.author_id == author_id, Comment.is_deleted == False)
            .order_by(desc(Comment.created_at))
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def update_author_info(
        self, author_id: uuid.UUID, avatar_url: str | None, username: str | None = None
    ) -> None:
        values: dict = {"author_avatar_url": avatar_url}
        if username is not None:
            values["author_username"] = username
        await self.db.execute(
            update(Comment).where(Comment.author_id == author_id).values(**values)
        )
        await self.db.flush()
