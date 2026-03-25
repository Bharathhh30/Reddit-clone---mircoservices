
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.enums import VoteValue
from src.models.vote import Vote
from src.schemas.vote import VoteCreate

class VoteRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_vote(self, user_id: str, target_id: str, target_type: str) -> Vote:
        result = await self.db.execute(select(Vote).where(Vote.user_id == user_id).where(Vote.target_id == target_id).where(Vote.target_type == target_type))
        return result.scalar_one_or_none()

    async def create_vote(self, vote: VoteCreate, user_id: str) -> Vote:
        vote_model = Vote(
            user_id = user_id,
            target_id = vote.target_id,
            target_type = vote.target_type,
            value = vote.value
        )

        self.db.add(vote_model)
        return vote_model

    async def update_vote(self, vote_id: str, value: VoteValue) -> Vote:
        result = await self.db.execute(select(Vote).where(Vote.id == vote_id))
        vote = result.scalar_one_or_none()

        vote.value = value
        return vote

    async def delete_vote(self, vote_id: str) -> bool:
        result = await self.db.execute(select(Vote).where(Vote.id == vote_id))
        vote = result.scalar_one_or_none()
        if not vote:
            return False
        
        await self.db.delete(vote)

        return True
    

     