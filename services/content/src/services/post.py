import uuid
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.post import PostRepository
from ..repositories.vote import VoteRepository
from ..repositories.tag import TagRepository
from ..schemas.post import PostCreate, PostUpdate, PostResponse
from ..core.community_client import check_community_ban, check_community_membership, get_community_type, get_private_community_ids, get_user_community_ids
from ..core.rabbitmq import publish_post_created, publish_post_updated
from ..core.enums import PostType, VoteType
from ..core.redis import get_cached, set_cached, invalidate, invalidate_pattern, get_redis


class PostService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = PostRepository(db)
        self.vote_repo = VoteRepository(db)
        self.tag_repo = TagRepository(db)

    async def _filter_private_posts(self, posts: list, user_id: Optional[uuid.UUID]) -> list:
        """Remove posts from private communities the user isn't a member of."""
        private_ids = await get_private_community_ids()
        if not private_ids:
            return posts
        private_set = set(private_ids)
        if user_id:
            member_ids = await get_user_community_ids(user_id)
            member_set = set(member_ids)
        else:
            member_set = set()
        return [p for p in posts if p.community_id not in private_set or p.community_id in member_set]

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

        response = PostResponse.model_validate(post)

        if data.tags:
            response.tags = await self.tag_repo.set_post_tags(post.id, data.tags)
            await self.db.commit()
            await self._update_community_recent_tags(data.community_id, data.tags)

        return response

    async def get_post(self, post_id: uuid.UUID, user_id: Optional[uuid.UUID] = None) -> PostResponse:
        cache_key = f"content:post:{post_id}"
        cached = await get_cached(cache_key)
        if cached:
            response = PostResponse(**cached)
        else:
            post = await self.repo.get_by_id(post_id)
            if not post:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
                )
            response = PostResponse.model_validate(post)
            response.tags = await self.tag_repo.get_post_tags(post_id)
            if not post.is_removed and not post.is_deleted:
                await set_cached(cache_key, response.model_dump())

        # Block non-members from viewing private community posts
        community_type = await get_community_type(response.community_id)
        if community_type == "private":
            if not user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This post belongs to a private community",
                )
            member = await check_community_membership(response.community_id, user_id)
            if not member:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="This post belongs to a private community",
                )

        if user_id:
            votes = await self.vote_repo.get_user_votes_for_targets(user_id, [response.id], VoteType.POST)
            response.user_vote = votes.get(response.id)
        return response

    async def list_community_posts(
        self, community_id: uuid.UUID, limit: int = 20, offset: int = 0, sort: str = "hot",
        user_id: Optional[uuid.UUID] = None,
    ) -> List[PostResponse]:
        posts = await self.repo.list_by_community(community_id, limit, offset, sort)
        responses = [PostResponse.model_validate(p) for p in posts]
        if responses:
            tags_map = await self.tag_repo.get_posts_tags([r.id for r in responses])
            for r in responses:
                r.tags = tags_map.get(r.id, [])
        if user_id and responses:
            votes = await self.vote_repo.get_user_votes_for_targets(
                user_id, [r.id for r in responses], VoteType.POST
            )
            for r in responses:
                r.user_vote = votes.get(r.id)
        return responses

    async def list_user_posts(
        self, author_id: uuid.UUID, limit: int = 20, offset: int = 0,
        user_id: Optional[uuid.UUID] = None,
    ) -> List[PostResponse]:
        posts = await self.repo.list_by_author(author_id, limit, offset)
        posts = await self._filter_private_posts(posts, user_id)
        responses = [PostResponse.model_validate(p) for p in posts]
        if responses:
            tags_map = await self.tag_repo.get_posts_tags([r.id for r in responses])
            for r in responses:
                r.tags = tags_map.get(r.id, [])
        if user_id and responses:
            votes = await self.vote_repo.get_user_votes_for_targets(
                user_id, [r.id for r in responses], VoteType.POST
            )
            for r in responses:
                r.user_vote = votes.get(r.id)
        return responses

    async def update_post(
        self, post_id: uuid.UUID, data: PostUpdate, user_id: uuid.UUID
    ) -> PostResponse:
        post = await self.repo.get_by_id(post_id)
        if not post or post.is_removed or post.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )
        if post.author_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Not the post author"
            )

        updates = data.model_dump(exclude_none=True)
        tag_names = updates.pop("tags", None)
        post = await self.repo.update(post, **updates)
        await self.db.commit()

        response = PostResponse.model_validate(post)
        if tag_names is not None:
            response.tags = await self.tag_repo.set_post_tags(post.id, tag_names)
            await self.db.commit()
            await self._update_community_recent_tags(post.community_id, tag_names)
        else:
            response.tags = await self.tag_repo.get_post_tags(post.id)

        await publish_post_updated(
            post_id=str(post.id),
            title=post.title,
            body=post.body,
            updated_at=post.updated_at.isoformat(),
        )

        await invalidate(f"content:post:{post_id}")
        await invalidate_pattern(f"content:community_posts:{post.community_id}:*")

        return response

    async def delete_post(self, post_id: uuid.UUID, user_id: uuid.UUID) -> None:
        post = await self.repo.get_by_id(post_id)
        if not post or post.is_deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
            )
        if post.author_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Not the post author"
            )
        await self.repo.update(post, is_deleted=True)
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

    async def list_posts_by_tag(
        self, tag_name: str, limit: int = 20, offset: int = 0,
        user_id: Optional[uuid.UUID] = None,
    ) -> List[PostResponse]:
        post_ids = await self.tag_repo.get_post_ids_by_tag(tag_name, limit, offset)
        if not post_ids:
            return []
        posts = []
        for pid in post_ids:
            post = await self.repo.get_by_id(pid)
            if post and not post.is_removed:
                posts.append(post)
        posts = await self._filter_private_posts(posts, user_id)
        responses = [PostResponse.model_validate(p) for p in posts]
        if responses:
            tags_map = await self.tag_repo.get_posts_tags([r.id for r in responses])
            for r in responses:
                r.tags = tags_map.get(r.id, [])
        if user_id and responses:
            votes = await self.vote_repo.get_user_votes_for_targets(
                user_id, [r.id for r in responses], VoteType.POST
            )
            for r in responses:
                r.user_vote = votes.get(r.id)
        return responses

    RECENT_TAGS_KEY = "content:community_recent_tags:{community_id}"
    RECENT_TAGS_MAX = 20
    RECENT_TAGS_TTL = 60 * 60 * 24 * 7  # 7 days

    async def _update_community_recent_tags(
        self, community_id: uuid.UUID, tag_names: List[str]
    ) -> None:
        r = get_redis()
        key = self.RECENT_TAGS_KEY.format(community_id=community_id)
        for tag in tag_names:
            await r.zincrby(key, 1, tag.strip().lower())
        await r.zremrangebyrank(key, 0, -(self.RECENT_TAGS_MAX + 1))
        await r.expire(key, self.RECENT_TAGS_TTL)

    @staticmethod
    async def get_community_recent_tags(community_id: uuid.UUID, limit: int = 15) -> List[str]:
        r = get_redis()
        key = PostService.RECENT_TAGS_KEY.format(community_id=community_id)
        tags = await r.zrevrange(key, 0, limit - 1)
        return list(tags)

    async def get_community_stats(self, community_id: uuid.UUID) -> dict:
        """Return post stats needed for community health score calculation."""
        return await self.repo.get_community_stats(community_id)
