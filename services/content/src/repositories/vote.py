import uuid
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..models.vote import Vote
from ..core.enums import VoteType, VoteValue


class VoteRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_vote(
        self, user_id: uuid.UUID, target_id: uuid.UUID, target_type: VoteType
    ) -> Optional[Vote]:
        result = await self.db.execute(
            select(Vote).where(
                Vote.user_id == user_id,
                Vote.target_id == target_id,
                Vote.target_type == target_type,
            )
        )
        return result.scalar_one_or_none()

    async def create(self, **kwargs) -> Vote:
        vote = Vote(**kwargs)
        self.db.add(vote)
        await self.db.flush()
        await self.db.refresh(vote)
        return vote

    async def update_value(self, vote: Vote, new_value: VoteValue) -> Vote:
        vote.value = new_value
        await self.db.flush()
        await self.db.refresh(vote)
        return vote

    async def delete(self, vote: Vote) -> None:
        await self.db.delete(vote)
        await self.db.flush()
