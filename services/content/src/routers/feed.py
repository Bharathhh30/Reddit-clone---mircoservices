from typing import List, Optional
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from ..schemas.post import PostResponse
from ..core.dependencies import PostServiceDep
from ..core.security import decode_token
from ..core.community_client import get_user_community_ids
from uuid import UUID

router = APIRouter(prefix="/feed", tags=["feed"])

http_bearer = HTTPBearer(auto_error=False)


@router.get("/", response_model=List[PostResponse])
async def get_feed(
    svc: PostServiceDep,
    limit: int = 20,
    offset: int = 0,
    sort: str = "hot",
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
):
    """Feed with sort (hot/new/top) and optional personalization for logged-in users."""
    community_ids = None

    if credentials:
        try:
            payload = decode_token(credentials.credentials)
            user_id = payload.get("sub")
            if user_id:
                ids = await get_user_community_ids(UUID(user_id))
                if ids:
                    community_ids = ids
        except Exception:
            pass  # Invalid token → fall back to global feed

    if sort not in ("hot", "new", "top"):
        sort = "hot"

    posts = await svc.repo.list_feed(
        limit=limit, offset=offset, sort=sort, community_ids=community_ids
    )
    return [PostResponse.model_validate(p) for p in posts]
