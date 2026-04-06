from typing import Annotated, NamedTuple, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from .security import decode_token
from ..database import get_db
from ..services.post import PostService
from ..services.comment import CommentService
from ..services.vote import VoteService

http_bearer = HTTPBearer()
optional_http_bearer = HTTPBearer(auto_error=False)
db_dependency = Annotated[AsyncSession, Depends(get_db)]


class AuthUser(NamedTuple):
    id: UUID
    username: str
    avatar_url: str


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(http_bearer),
) -> AuthUser:
    try:
        payload = decode_token(credentials.credentials)
        user_id: str | None = payload.get("sub")
        username: str = payload.get("username", "")
        avatar_url: str = payload.get("avatar_url", "")
        if not user_id:
            raise HTTPException(status_code=401, detail="Could not validate user")
        return AuthUser(id=UUID(user_id), username=username, avatar_url=avatar_url)
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate user")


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


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(optional_http_bearer),
) -> Optional[AuthUser]:
    if not credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        user_id: str | None = payload.get("sub")
        username: str = payload.get("username", "")
        avatar_url: str = payload.get("avatar_url", "")
        if not user_id:
            return None
        return AuthUser(id=UUID(user_id), username=username, avatar_url=avatar_url)
    except JWTError:
        return None


optional_user_dependency = Annotated[Optional[AuthUser], Depends(get_optional_current_user)]

# Short aliases
CurrentUser = current_user_dependency
OptionalUser = optional_user_dependency
PostServiceDep = post_service_dependency
CommentServiceDep = comment_service_dependency
VoteServiceDep = vote_service_dependency
