
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.enums import VoteType
from src.repositories.comment import CommentRepository
from src.repositories.post import PostRepository
from src.repositories.vote import VoteRepository
from src.schemas.vote import VoteCreate


class VoteService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.vote_repo = VoteRepository(db)
        self.post_repo = PostRepository(db)
        self.comment_repo = CommentRepository(db)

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
            await self.vote_repo.create_vote(vote_data, user_id)
            target.vote_score += vote_data.value.value

        elif vote.value == vote_data.value:
            await self.vote_repo.delete_vote(vote.id)
            target.vote_score -= vote_data.value.value

        else:
            print(vote.value, vote_data.value,"here")
            print(f"flipping vote")
            print(f"score change: {vote_data.value.value} - {vote.value.value}: {vote_data.value.value - vote.value.value}")
            await self.vote_repo.update_vote(vote.id, vote_data.value)
            await self.db.refresh(target)
            print(target.vote_score , "haha")
            target.vote_score += (vote_data.value.value - vote.value.value)
            print(f"new score: {target.vote_score}")

        await self.db.commit()
        await self.db.refresh(target)

        return target
    
# ed812396-565c-43f6-9add-b0f858de5a5a