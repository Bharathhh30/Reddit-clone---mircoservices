from typing import Annotated
from uuid import UUID
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from .security import decode_token
from ..database import get_db
from ..services.user import UserProfileService


http_bearer = HTTPBearer()

db_dependency = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(http_bearer)
    ) -> UUID:
    try:
        payload = decode_token(credentials.credentials)
        user_id: str | None = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Could not validate user")
        return UUID(user_id)
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate user")


current_user_dependency = Annotated[UUID, Depends(get_current_user)]


def get_user_service(db: db_dependency) -> UserProfileService:
    return UserProfileService(db)

user_service_dependency = Annotated[UserProfileService, Depends(get_user_service)]
