from typing import Annotated, NamedTuple
from uuid import UUID

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..services.community import CommunityService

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


async def get_community_service(db: db_dependency) -> CommunityService:
    return CommunityService(db)


current_user_dependency = Annotated[AuthUser, Depends(get_current_user)]
community_service_dependency = Annotated[CommunityService, Depends(get_community_service)]
