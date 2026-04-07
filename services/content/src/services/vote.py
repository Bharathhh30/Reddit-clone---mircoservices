import uuid
from fastapi import HTTPException, status
from sqlalchemy import update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.vote import VoteRepository
from ..repositories.post import PostRepository
from ..repositories.comment import CommentRepository
from ..schemas.vote import VoteCreate, VoteResponse, VoteActionResponse
from ..core.enums import VoteType, VoteValue
from ..core.community_client import check_community_ban
from ..core.rabbitmq import publish_vote_cast
from ..models.post import Post
from ..models.comment import Comment


class VoteService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.vote_repo = VoteRepository(db)
        self.post_repo = PostRepository(db)
        self.comment_repo = CommentRepository(db)

    async def _get_target(self, target_id: uuid.UUID, target_type: VoteType):
        if target_type == VoteType.POST:
            target = await self.post_repo.get_by_id(target_id)
            if not target or target.is_removed:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Post not found"
                )
        else:
            target = await self.comment_repo.get_by_id(target_id)
            if not target or target.is_deleted:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found"
                )
        return target

    async def _get_community_id(self, target, target_type: VoteType) -> uuid.UUID:
        """Resolve community_id for ban check — posts have it directly, comments need their post."""
        if target_type == VoteType.POST:
            return target.community_id
        post = await self.post_repo.get_by_id(target.post_id)
        return post.community_id

    async def _atomic_score_update(self, target_id: uuid.UUID, target_type: VoteType, delta: int):
        """SQL-level atomic increment to avoid race conditions."""
        if target_type == VoteType.POST:
            stmt = sa_update(Post).where(Post.id == target_id).values(vote_score=Post.vote_score + delta)
        else:
            stmt = sa_update(Comment).where(Comment.id == target_id).values(vote_score=Comment.vote_score + delta)
        await self.db.execute(stmt)

    async def cast_vote(
        self, data: VoteCreate, user_id: uuid.UUID
    ) -> VoteActionResponse:
        target = await self._get_target(data.target_id, data.target_type)

        community_id = await self._get_community_id(target, data.target_type)
        if await check_community_ban(community_id, user_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are banned from this community",
            )

        existing = await self.vote_repo.get_vote(user_id, data.target_id, data.target_type)

        if not existing:
            # New vote
            await self.vote_repo.create(
                user_id=user_id,
                target_id=data.target_id,
                target_type=data.target_type,
                value=data.value,
            )
            await self._atomic_score_update(data.target_id, data.target_type, data.value.value)
            await self.db.commit()
            await self.db.refresh(target)
            await publish_vote_cast(
                action="created",
                target_id=str(data.target_id),
                target_type=data.target_type.value,
                voter_id=str(user_id),
                target_author_id=str(target.author_id),
                value=data.value.value,
            )
            new_vote = await self.vote_repo.get_vote(user_id, data.target_id, data.target_type)
            return VoteActionResponse(
                action="created",
                vote_score=target.vote_score,
                vote=VoteResponse.model_validate(new_vote),
            )

        elif existing.value == data.value:
            # Same vote = undo
            previous = existing.value.value
            await self.vote_repo.delete(existing)
            await self._atomic_score_update(data.target_id, data.target_type, -previous)
            await self.db.commit()
            await self.db.refresh(target)
            await publish_vote_cast(
                action="removed",
                target_id=str(data.target_id),
                target_type=data.target_type.value,
                voter_id=str(user_id),
                target_author_id=str(target.author_id),
                value=data.value.value,
            )
            return VoteActionResponse(
                action="removed",
                vote_score=target.vote_score,
                vote=None,
            )

        else:
            # Flip vote
            previous = existing.value.value
            karma_delta = data.value.value - previous
            await self.vote_repo.update_value(existing, data.value)
            await self._atomic_score_update(data.target_id, data.target_type, karma_delta)
            await self.db.commit()
            await self.db.refresh(target)
            await publish_vote_cast(
                action="flipped",
                target_id=str(data.target_id),
                target_type=data.target_type.value,
                voter_id=str(user_id),
                target_author_id=str(target.author_id),
                value=data.value.value,
            )
            updated = await self.vote_repo.get_vote(user_id, data.target_id, data.target_type)
            return VoteActionResponse(
                action="flipped",
                vote_score=target.vote_score,
                vote=VoteResponse.model_validate(updated),
            )

    async def get_my_vote(
        self,
        target_id: uuid.UUID,
        target_type: VoteType,
        user_id: uuid.UUID,
    ) -> VoteResponse | None:
        vote = await self.vote_repo.get_vote(user_id, target_id, target_type)
        if not vote:
            return None
        return VoteResponse.model_validate(vote)
