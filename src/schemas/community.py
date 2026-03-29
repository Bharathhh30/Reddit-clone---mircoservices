from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from src.core.enums import CommunityRole, CommunityType


class CommunityCreate(BaseModel):
    title: str
    description: Optional[str] = None
    rules: Optional[str] = None
    avatar_url: Optional[str] = None
    community_type: CommunityType
    karma_threshold: Optional[int] = 0
    

class CommunityUpdate(BaseModel):
    title: Optional[str] = None
    slug : Optional[str] = None
    description: Optional[str] = None
    rules: Optional[str] = None
    avatar_url: Optional[str] = None
    community_type: Optional[CommunityType] = None
    karma_threshold: Optional[int] = None

    class Config:
        from_attributes = True


class CommunityResponse(BaseModel):
    id: str
    title: str
    slug: str
    description: Optional[str] = None
    rules: Optional[str] = None
    creator_id: str 
    avatar_url: Optional[str] = None
    community_type: CommunityType
    karma_threshold: Optional[int] = None
    member_count: int
    health_score: Optional[float] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class CommunityMemberResponse(BaseModel):
    id: str
    user_id: str
    community_id: str
    role: CommunityRole
    joined_at: datetime

    class Config:
        from_attributes = True