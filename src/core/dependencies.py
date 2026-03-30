



from src.services.dashboard import DashboardService

from src.services.notification import NotificationService

from src.services.search import SearchService

from src.core.redis import is_token_blacklisted
from src.services.email_token import EmailTokenService
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated
from src.core.config import settings
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from src.database import get_db
from src.models.user import User
from src.services.comment import CommentService
from src.services.community import CommunityService
from src.services.post import PostService
from src.services.user import UserService
from src.services.vote import VoteService
from src.services.token import TokenService


oauth2_bearer = OAuth2PasswordBearer(tokenUrl="auth/login")

db_dependency = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(db: db_dependency, token: Annotated[str, Depends(oauth2_bearer)]):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if await is_token_blacklisted(token):
            raise HTTPException(status_code=401,detail='token blacklisted , go re-login')
        username: str = payload.get('username')
        user_id: str = payload.get('sub')
        role: str = payload.get('role')

        

        if username is None or user_id is None:
            raise HTTPException(status_code=401,detail='Could not validate user')

        service = UserService(db)  
        return await service.get_by_id(user_id)
    except JWTError:
        raise HTTPException(status_code=401,
                            detail='could not validate user.')
    

current_user_dependency = Annotated[User, Depends(get_current_user)]

async def get_community_service(db: db_dependency) -> CommunityService:
    return CommunityService(db)


async def get_post_service(db: db_dependency) -> PostService:
    return PostService(db)

async def get_comment_service(db: db_dependency) -> CommentService:
    return CommentService(db)

async def get_vote_service(db: db_dependency) -> VoteService:
    return VoteService(db)

async def get_user_service(db: db_dependency) -> UserService:
    return UserService(db)

async def get_email_token_service(db: db_dependency) -> EmailTokenService:
    return EmailTokenService(db)

async def get_refresh_token_service(db: db_dependency) -> TokenService:
    return TokenService(db)

async def get_search_service(db: db_dependency) -> SearchService:
    return SearchService(db)

async def get_notification_service(db: db_dependency) -> NotificationService:
    return NotificationService(db)


async def get_dashboard_service(db: db_dependency) -> DashboardService:
    return DashboardService(db)


community_service_dependency = Annotated[CommunityService, Depends(get_community_service)]
post_service_dependency = Annotated[PostService, Depends(get_post_service)]
comment_service_dependency = Annotated[CommentService, Depends(get_comment_service)]
vote_service_dependency = Annotated[VoteService, Depends(get_vote_service)]
user_service_dependency = Annotated[UserService, Depends(get_user_service)]
email_token_service_dependency = Annotated[EmailTokenService, Depends(get_email_token_service)]
refresh_token_service_dependency = Annotated[TokenService, Depends(get_refresh_token_service)]
search_service_dependency = Annotated[SearchService, Depends(get_search_service)]
notification_service_dependency = Annotated[NotificationService, Depends(get_notification_service)]
dashboard_service_dependency = Annotated[DashboardService, Depends(get_dashboard_service)]