from typing import Annotated, NamedTuple, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..services.post import PostService
from ..services.comment import CommentService
from ..services.vote import VoteService

db_dependency = Annotated[AsyncSession, Depends(get_db)]


class AuthUser(NamedTuple):
    id: UUID
    username: str
    avatar_url: str


async def get_current_user(request: Request) -> AuthUser:
    """Read gateway-injected X-User-* headers."""
    user_id = request.headers.get("x-user-id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        return AuthUser(
            id=UUID(user_id),
            username=request.headers.get("x-username", ""),
            avatar_url=request.headers.get("x-avatar-url", ""),
        )
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid user identity")


async def get_post_service(db: db_dependency) -> PostService:
    return PostService(db)


async def get_comment_service(db: db_dependency) -> CommentService:
    return CommentService(db)


async def get_vote_service(db: db_dependency) -> VoteService:
    return VoteService(db)


current_user_dependency = Annotated[AuthUser, Depends(get_current_user)]
post_service_dependency = Annotated[PostService, Depends(get_post_service)]
comment_service_dependency = Annotated[CommentService, Depends(get_comment_service)]
vote_service_dependency = Annotated[VoteService, Depends(get_vote_service)]


async def get_optional_current_user(request: Request) -> Optional[AuthUser]:
    """Read gateway-injected X-User-* headers — returns None if absent."""
    user_id = request.headers.get("x-user-id")
    if not user_id:
        return None
    try:
        return AuthUser(
            id=UUID(user_id),
            username=request.headers.get("x-username", ""),
            avatar_url=request.headers.get("x-avatar-url", ""),
        )
    except ValueError:
        return None


optional_user_dependency = Annotated[Optional[AuthUser], Depends(get_optional_current_user)]

# Short aliases
CurrentUser = current_user_dependency
OptionalUser = optional_user_dependency
PostServiceDep = post_service_dependency
CommentServiceDep = comment_service_dependency
VoteServiceDep = vote_service_dependency
