from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.search import SearchRepository
from ..schemas.search import (
    SearchResponse,
    PostSearchResult,
    CommunitySearchResult,
    CommentSearchResult,
    UserSearchResult,
)

MIN_QUERY_LENGTH = 2


class SearchService:
    def __init__(self, db: AsyncSession):
        self.repo = SearchRepository(db)

    async def search(
        self,
        q: str,
        search_type: str,
        skip: int,
        limit: int,
    ) -> SearchResponse:
        q = q.strip()
        if len(q) < MIN_QUERY_LENGTH:
            return SearchResponse()

        if search_type == "posts":
            rows = await self.repo.search_posts(q, skip, limit)
            return SearchResponse(posts=[PostSearchResult.model_validate(r) for r in rows])

        if search_type == "communities":
            rows = await self.repo.search_communities(q, skip, limit)
            return SearchResponse(communities=[CommunitySearchResult.model_validate(r) for r in rows])

        if search_type == "comments":
            rows = await self.repo.search_comments(q, skip, limit)
            return SearchResponse(comments=[CommentSearchResult.model_validate(r) for r in rows])

        if search_type == "media":
            rows = await self.repo.search_media(q, skip, limit)
            return SearchResponse(posts=[PostSearchResult.model_validate(r) for r in rows])

        if search_type == "people":
            rows = await self.repo.search_people(q, skip, limit)
            return SearchResponse(people=[UserSearchResult.model_validate(r) for r in rows])

        # "all" — run searches sequentially (single async session)
        posts = await self.repo.search_posts(q, 0, limit)
        communities = await self.repo.search_communities(q, 0, limit)
        comments = await self.repo.search_comments(q, 0, limit)
        people = await self.repo.search_people(q, 0, limit)

        return SearchResponse(
            posts=[PostSearchResult.model_validate(r) for r in posts],
            communities=[CommunitySearchResult.model_validate(r) for r in communities],
            comments=[CommentSearchResult.model_validate(r) for r in comments],
            people=[UserSearchResult.model_validate(r) for r in people],
        )
