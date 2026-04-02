from typing import List
from fastapi import APIRouter
from ..schemas.post import PostResponse
from ..core.dependencies import PostServiceDep

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("/", response_model=List[PostResponse])
async def get_feed(
    svc: PostServiceDep,
    limit: int = 20,
    offset: int = 0,
):
    """Global feed — all non-removed posts sorted by score then recency."""
    posts = await svc.repo.list_feed(limit, offset)
    return [PostResponse.model_validate(p) for p in posts]
