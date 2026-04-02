from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.post_search import PostSearch
from ..models.community_search import CommunitySearch
from ..models.comment_search import CommentSearch
from ..models.user_search import UserSearch


class SearchRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def search_posts(self, q: str, skip: int, limit: int) -> list[PostSearch]:
        pattern = f"%{q}%"
        stmt = (
            select(PostSearch)
            .where(or_(PostSearch.title.ilike(pattern), PostSearch.body.ilike(pattern)))
            .order_by(PostSearch.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def search_media(self, q: str, skip: int, limit: int) -> list[PostSearch]:
        pattern = f"%{q}%"
        stmt = (
            select(PostSearch)
            .where(
                PostSearch.post_type.in_(["IMAGE", "LINK"]),
                or_(PostSearch.title.ilike(pattern), PostSearch.body.ilike(pattern)),
            )
            .order_by(PostSearch.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def search_communities(self, q: str, skip: int, limit: int) -> list[CommunitySearch]:
        pattern = f"%{q}%"
        stmt = (
            select(CommunitySearch)
            .where(
                or_(
                    CommunitySearch.name.ilike(pattern),
                    CommunitySearch.description.ilike(pattern),
                )
            )
            .order_by(CommunitySearch.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def search_comments(self, q: str, skip: int, limit: int) -> list[CommentSearch]:
        pattern = f"%{q}%"
        stmt = (
            select(CommentSearch)
            .where(CommentSearch.body.ilike(pattern))
            .order_by(CommentSearch.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def search_people(self, q: str, skip: int, limit: int) -> list[UserSearch]:
        pattern = f"%{q}%"
        stmt = (
            select(UserSearch)
            .where(
                or_(
                    UserSearch.username.ilike(pattern),
                    UserSearch.name.ilike(pattern),
                )
            )
            .order_by(UserSearch.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
