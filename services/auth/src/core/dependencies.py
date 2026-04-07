from typing import Annotated
from uuid import UUID
from jose import JWTError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from .security import decode_token
from .redis import is_token_blacklisted
from ..database import get_db
from ..repositories.user import UserRepository
from ..models.user import User
from ..services.auth import AuthService

http_bearer = HTTPBearer()
db_dependency = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
        db: db_dependency,
        credentials: HTTPAuthorizationCredentials = Depends(http_bearer)
    ) -> User:

    try:
        token = credentials.credentials
        payload = decode_token(token)

        if await is_token_blacklisted(token):
            raise HTTPException(status_code=401, detail="Token has been revoked")

        user_id: str | None = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401, detail="Could not validate user")

        user = await UserRepository(db).get_by_id(UUID(user_id))
        if not user:
            raise HTTPException(status_code=401, detail="Could not validate user")

        return user

    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate user")


current_user_dependency = Annotated[User, Depends(get_current_user)]


def get_auth_service(db: db_dependency) -> AuthService:
    return AuthService(db)

auth_service_dependency = Annotated[AuthService, Depends(get_auth_service)]

