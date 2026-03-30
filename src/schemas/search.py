

from pydantic import BaseModel
from src.schemas.community import CommunityResponse
from src.schemas.post import PostResponse
from src.schemas.user import UserResponse


class SearchResponse(BaseModel):
    posts: list[PostResponse]
    communities: list[CommunityResponse]
    users: list[UserResponse]