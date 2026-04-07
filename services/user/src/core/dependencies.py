from typing import Annotated
from uuid import UUID
from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..services.user import UserProfileService


db_dependency = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(request: Request) -> UUID:
    """Read gateway-injected X-User-Id header."""
    user_id = request.headers.get("x-user-id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        return UUID(user_id)
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid user identity")


current_user_dependency = Annotated[UUID, Depends(get_current_user)]


def get_user_service(db: db_dependency) -> UserProfileService:
    return UserProfileService(db)

user_service_dependency = Annotated[UserProfileService, Depends(get_user_service)]
