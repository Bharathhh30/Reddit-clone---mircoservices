from src.repositories.post import PostRepository

from src.repositories.community import CommunityRepository

from src.repositories.user import UserRepository
from sqlalchemy.ext.asyncio import AsyncSession

class SearchService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.community_repo = CommunityRepository(db)
        self.post_repo = PostRepository(db)

    async def search(self, q: str, search_type: str, skip: int, limit: int):
        q = q.strip()
        if not q:
            return {"posts": [], "communities": [], "users": []}
        
        if search_type == "all":
            return {
                "posts": await self.post_repo.search(q, skip, limit),
                "communities": await self.community_repo.search(q, skip, limit),
                "users": await self.user_repo.search(q, skip, limit),
            }
        elif search_type == "posts":
            return {"posts": await self.post_repo.search(q, skip, limit), "communities": [], "users": []}
        elif search_type == "communities":
            return {"posts": [], "communities": await self.community_repo.search(q, skip, limit), "users": []}
        elif search_type == "users":
            return {"posts": [], "communities": [], "users": await self.user_repo.search(q, skip, limit)}
        else:
            return {"posts": [], "communities": [], "users": []}