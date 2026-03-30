
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from src.models.comment import Comment
from src.schemas.comment import CommentCreate, CommentUpdate

class CommentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_comment(self, comment: CommentCreate, author_id: str, path: str, depth: int, comment_id: str) -> Comment:
        comment_model = Comment(
            id = comment_id,
            post_id = comment.post_id,
            author_id = author_id,
            parent_id = comment.parent_id,
            content = comment.content,
            path = path,
            depth = depth
        )

        self.db.add(comment_model)
        await self.db.commit()
        await self.db.refresh(comment_model)
        return comment_model

    async def get_by_id(self, comment_id: str) -> Optional[Comment]:
        result = await self.db.execute(select(Comment).where(Comment.id == comment_id))
        return result.scalar_one_or_none()

    async def get_by_post(self, post_id: str) -> List[Comment]:
        result = await self.db.execute(select(Comment).where(Comment.post_id == post_id).order_by(Comment.depth, Comment.created_at))
        return result.scalars().all()

    async def get_by_author(self, author_id: str) -> List[Comment]:
        result = await self.db.execute(select(Comment).where(Comment.author_id == author_id))
        return result.scalars().all()

    async def update_comment(self, update: CommentUpdate, comment_id: str) -> Optional[Comment]:
        result = await self.db.execute(select(Comment).where(Comment.id == comment_id))
        comment = result.scalar_one_or_none()

        if not comment:
            return None
        
        update_data = update.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(comment, field, value)
        comment.is_edited = True
        
        await self.db.commit()
        await self.db.refresh(comment)
        return comment


    async def soft_delete_comment(self, comment_id: str) -> bool:
        result = await self.db.execute(select(Comment).where(Comment.id == comment_id))
        comment = result.scalar_one_or_none()

        if not comment:
            return False
        
        comment.is_deleted = True
        await self.db.commit()
        await self.db.refresh(comment)
        return True

    async def get_total_count(self) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Comment).where(Comment.is_deleted == False)
        )
        return result.scalar()

    async def get_by_user_count(self, user_id: str) -> int:
        result = await self.db.execute(
            select(func.count()).select_from(Comment)
            .where(Comment.author_id == user_id)
            .where(Comment.is_deleted == False)
        )
        return result.scalar()