from typing import Annotated, Literal
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_db
from ...services.search import SearchService
from ...schemas.search import SearchResponse

router = APIRouter(prefix="/search", tags=["Search"])

db_dependency = Annotated[AsyncSession, Depends(get_db)]

SearchType = Literal["all", "posts", "communities", "comments", "media", "people"]


@router.get("/", response_model=SearchResponse)
async def search(
    db: db_dependency,
    q: str = Query(default="", description="Search query"),
    search_type: SearchType = Query(default="all", alias="type"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> SearchResponse:
    service = SearchService(db)
    return await service.search(q=q, search_type=search_type, skip=skip, limit=limit)
