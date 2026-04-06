import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.post import PostRepository
from ..schemas.post import PostCreate, PostUpdate, PostResponse
from ..core.community_client import check_community_ban, check_community_membership
from ..core.rabbitmq import publish_post_created, publish_post_updated
from ..core.enums import PostType
from ..core.redis import get_cached, set_cached, invalidate, invalidate_pattern


class PostService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = PostRepository(db)

    @staticmethod
    def _infer_post_type(data: PostCreate) -> PostType:
        if data.media_url:
            return PostType.IMAGE
        if data.link_url:
            return PostType.LINK
        return PostType.TEXT

    async def create_post(self, data: PostCreate, author_id: uuid.UUID, author_username: str = "", author_avatar_url: str = "") -> PostResponse:
        is_banned = await check_community_ban(data.community_id, author_id)
        if is_banned:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are banned from this community",
            )

        member = await check_community_membership(data.community_id, author_id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You must be a member to post in this community",
            )

        post = await self.repo.create(
            title=data.title,
            body=data.body,
            media_url=data.media_url,
            link_url=data.link_url,
            post_type=self._infer_post_type(data),
            community_id=data.community_id,
            author_id=author_id,
            author_username=author_username or None,
            author_avatar_url=author_avatar_url or None,
        )
        await self.db.commit()

        await publish_post_created(
            post_id=str(post.id),
            title=post.title,
            body=post.body,
            post_type=post.post_type.value,
            author_id=str(post.author_id),
            community_id=str(post.community_id),
            created_at=post.created_at.isoformat(),
        )

        await invalidate_pattern(f"content:community_posts:{post.community_id}:*")

        return PostResponse.model_validate(post)

    async def get_post(self, post_id: uuid.UUID) -> PostResponse:
        cache_key = f"content:post:{post_id}"
        cached = await get_cached(cache_key)
        if cached:
            return PostResponse(**cached)

        post = await self.repo.get_by_id(post_id)
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )
        response = PostResponse.model_validate(post)
        if not post.is_removed:
            await set_cached(cache_key, response.model_dump())
        return response

    async def list_community_posts(
        self, community_id: uuid.UUID, limit: int = 20, offset: int = 0, sort: str = "hot"
    ) -> List[PostResponse]:
        posts = await self.repo.list_by_community(community_id, limit, offset, sort)
        return [PostResponse.model_validate(p) for p in posts]

    async def list_user_posts(
        self, author_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> List[PostResponse]:
        posts = await self.repo.list_by_author(author_id, limit, offset)
        return [PostResponse.model_validate(p) for p in posts]

    async def update_post(
        self, post_id: uuid.UUID, data: PostUpdate, user_id: uuid.UUID
    ) -> PostResponse:
        post = await self.repo.get_by_id(post_id)
        if not post or post.is_removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )
        if post.author_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Not the post author"
            )

        updates = data.model_dump(exclude_none=True)
        post = await self.repo.update(post, **updates)
        await self.db.commit()

        await publish_post_updated(
            post_id=str(post.id),
            title=post.title,
            body=post.body,
            updated_at=post.updated_at.isoformat(),
        )

        await invalidate(f"content:post:{post_id}")
        await invalidate_pattern(f"content:community_posts:{post.community_id}:*")

        return PostResponse.model_validate(post)

    async def delete_post(self, post_id: uuid.UUID, user_id: uuid.UUID) -> None:
        post = await self.repo.get_by_id(post_id)
        if not post or post.is_removed:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )
        if post.author_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Not the post author"
            )
        await self.repo.update(post, is_removed=True, removed_by=user_id)
        await self.db.commit()

        await invalidate(f"content:post:{post_id}")
        await invalidate_pattern(f"content:community_posts:{post.community_id}:*")

    async def remove_post(
        self, post_id: uuid.UUID, moderator_id: uuid.UUID
    ) -> PostResponse:
        """Moderator/admin soft-remove."""
        post = await self.repo.get_by_id(post_id)
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )
        post = await self.repo.update(post, is_removed=True, removed_by=moderator_id)
        await self.db.commit()
        return PostResponse.model_validate(post)

    async def restore_post(
        self, post_id: uuid.UUID, moderator_id: uuid.UUID
    ) -> PostResponse:
        """Moderator/admin undo a soft-remove."""
        post = await self.repo.get_by_id(post_id)
        if not post:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )
        if not post.is_removed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Post is not removed"
            )
        post = await self.repo.update(post, is_removed=False, removed_by=None)
        await self.db.commit()
        return PostResponse.model_validate(post)

    async def list_removed_posts(
        self, community_id: uuid.UUID, limit: int = 20, offset: int = 0
    ) -> List[PostResponse]:
        """Mod dashboard: all soft-removed posts in a community."""
        posts = await self.repo.list_removed_by_community(community_id, limit, offset)
        return [PostResponse.model_validate(p) for p in posts]
