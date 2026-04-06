import uuid
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from ..models.tag import Tag, PostTag


class TagRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create(self, name: str) -> Tag:
        normalized = name.strip().lower()
        result = await self.db.execute(select(Tag).where(Tag.name == normalized))
        tag = result.scalar_one_or_none()
        if not tag:
            tag = Tag(name=normalized)
            self.db.add(tag)
            await self.db.flush()
        return tag

    async def get_or_create_many(self, names: List[str]) -> List[Tag]:
        tags = []
        for name in names:
            tag = await self.get_or_create(name)
            tags.append(tag)
        return tags

    async def set_post_tags(self, post_id: uuid.UUID, tag_names: List[str]) -> List[str]:
        # Remove existing post tags
        await self.db.execute(delete(PostTag).where(PostTag.post_id == post_id))
        await self.db.flush()

        if not tag_names:
            return []

        tags = await self.get_or_create_many(tag_names)
        for tag in tags:
            self.db.add(PostTag(post_id=post_id, tag_id=tag.id))
        await self.db.flush()
        return [t.name for t in tags]

    async def get_post_tags(self, post_id: uuid.UUID) -> List[str]:
        result = await self.db.execute(
            select(Tag.name)
            .join(PostTag, PostTag.tag_id == Tag.id)
            .where(PostTag.post_id == post_id)
        )
        return list(result.scalars().all())

    async def get_posts_tags(self, post_ids: List[uuid.UUID]) -> dict[uuid.UUID, List[str]]:
        if not post_ids:
            return {}
        result = await self.db.execute(
            select(PostTag.post_id, Tag.name)
            .join(Tag, PostTag.tag_id == Tag.id)
            .where(PostTag.post_id.in_(post_ids))
        )
        tags_map: dict[uuid.UUID, List[str]] = {pid: [] for pid in post_ids}
        for post_id, tag_name in result.all():
            tags_map[post_id].append(tag_name)
        return tags_map

    async def get_post_ids_by_tag(self, tag_name: str, limit: int = 20, offset: int = 0) -> List[uuid.UUID]:
        normalized = tag_name.strip().lower()
        result = await self.db.execute(
            select(PostTag.post_id)
            .join(Tag, PostTag.tag_id == Tag.id)
            .where(Tag.name == normalized)
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
