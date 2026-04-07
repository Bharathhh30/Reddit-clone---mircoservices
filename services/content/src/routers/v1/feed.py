from typing import List, Optional
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from ...schemas.post import PostResponse
from ...core.dependencies import PostServiceDep, OptionalUser
from ...core.security import decode_token
from ...core.community_client import get_user_community_ids, get_private_community_ids
from uuid import UUID

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("/", response_model=List[PostResponse])
async def get_feed(
    svc: PostServiceDep,
    auth_user: OptionalUser,
    limit: int = 20,
    offset: int = 0,
    sort: str = "hot",
    filter: str = "all",
):
    """Feed with sort (hot/new/top). filter=joined restricts to user's communities."""
    community_ids = None

    if filter == "joined" and auth_user:
        ids = await get_user_community_ids(auth_user.id)
        if ids:
            community_ids = ids

    if sort not in ("hot", "new", "top"):
        sort = "hot"

    posts = await svc.repo.list_feed(
        limit=limit, offset=offset, sort=sort, community_ids=community_ids
    )

    # Filter out private community posts for non-members
    private_ids = await get_private_community_ids()
    if private_ids:
        private_set = set(private_ids)
        if auth_user:
            user_community_ids = await get_user_community_ids(auth_user.id)
            member_set = set(user_community_ids)
        else:
            member_set = set()
        posts = [
            p for p in posts
            if p.community_id not in private_set or p.community_id in member_set
        ]

    responses = [PostResponse.model_validate(p) for p in posts]
    if responses:
        from ...repositories.tag import TagRepository
        tag_repo = TagRepository(svc.db)
        tags_map = await tag_repo.get_posts_tags([r.id for r in responses])
        for r in responses:
            r.tags = tags_map.get(r.id, [])
    if auth_user and responses:
        from ...repositories.vote import VoteRepository
        from ...core.enums import VoteType
        vote_repo = VoteRepository(svc.db)
        votes = await vote_repo.get_user_votes_for_targets(
            auth_user.id, [r.id for r in responses], VoteType.POST
        )
        for r in responses:
            r.user_vote = votes.get(r.id)
    return responses
