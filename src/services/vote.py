
from fastapi import HTTPException
from sqlalchemy import update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.connection_manager import manager
from src.core.enums import VoteType
from src.models.post import Post
from src.models.comment import Comment
from src.repositories.comment import CommentRepository
from src.repositories.post import PostRepository
from src.repositories.user import UserRepository
from src.repositories.vote import VoteRepository
from src.schemas.vote import VoteCreate


class VoteService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.vote_repo = VoteRepository(db)
        self.post_repo = PostRepository(db)
        self.comment_repo = CommentRepository(db)
        self.user_repo = UserRepository(db)

    async def _atomic_score_update(self, target_id, target_type: VoteType, delta: int):
        """SQL-level atomic increment to avoid race conditions."""
        if target_type == VoteType.POST:
            stmt = sa_update(Post).where(Post.id == target_id).values(vote_score=Post.vote_score + delta)
        else:
            stmt = sa_update(Comment).where(Comment.id == target_id).values(vote_score=Comment.vote_score + delta)
        await self.db.execute(stmt)

    async def cast_vote(self, vote_data: VoteCreate, user_id: str):
        if vote_data.target_type == VoteType.POST:
            target = await self.post_repo.get_by_id(vote_data.target_id)
        else:
            target = await self.comment_repo.get_by_id(vote_data.target_id)

        if not target:
            raise HTTPException(status_code=404, detail="Target not found")
        
        await self.db.refresh(target)
        vote = await self.vote_repo.get_vote(user_id, vote_data.target_id, vote_data.target_type)

        
        if not vote:
            karma_delta = vote_data.value.value
            await self.vote_repo.create_vote(vote_data, user_id)
            await self._atomic_score_update(vote_data.target_id, vote_data.target_type, vote_data.value.value)

        elif vote.value == vote_data.value:
            karma_delta = -vote_data.value.value
            await self.vote_repo.delete_vote(vote.id)
            await self._atomic_score_update(vote_data.target_id, vote_data.target_type, -vote_data.value.value)

        else:
            previous_value = vote.value.value
            karma_delta = vote_data.value.value - previous_value
            await self.vote_repo.update_vote(vote.id, vote_data.value)
            await self._atomic_score_update(vote_data.target_id, vote_data.target_type, karma_delta)

        await self.db.commit()
        await self.user_repo.update_karma(target.author_id, karma_delta)
        await self.db.refresh(target)

        if vote_data.target_type == VoteType.POST:

            await manager.broadcast_community(target.community_id, {
                "event_type": "vote_update",
                "data": {
                    "target_type": "post",
                    "id": target.id,
                    "vote_score": target.vote_score
                }
            })

            post_id = target.id
            message = {
                "event_type": "vote_update",
                "data": {
                    "target_type": "post",
                    "id": target.id,
                    "vote_score": target.vote_score
                }
            }
        else:
            post_id = target.post_id
            message = {
                "event_type": "vote_update",
                "data": {
                    "target_type": "comment",
                    "id": target.id,
                    "vote_score": target.vote_score
                }
            }

        await manager.broadcast(post_id, message)

        return target
    
