import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from ..core.enums import CommunityRole, CommunityType, MemberStatus


class CommunityCreate(BaseModel):
    title: str
    description: Optional[str] = None
    rules: Optional[str] = None
    avatar_url: Optional[str] = None
    community_type: CommunityType
    karma_threshold: Optional[int] = 0


class CommunityUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    rules: Optional[str] = None
    avatar_url: Optional[str] = None
    community_type: Optional[CommunityType] = None
    karma_threshold: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class CommunityResponse(BaseModel):
    id: uuid.UUID
    title: str
    slug: str
    description: Optional[str] = None
    rules: Optional[str] = None
    creator_id: uuid.UUID
    avatar_url: Optional[str] = None
    community_type: CommunityType
    karma_threshold: Optional[int] = None
    member_count: int
    post_count: int
    health_score: Optional[float] = None
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommunityMemberResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    community_id: uuid.UUID
    role: CommunityRole
    status: MemberStatus = MemberStatus.ACTIVE
    username: Optional[str] = None
    avatar_url: Optional[str] = None
    joined_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UpdateMemberRoleRequest(BaseModel):
    role: CommunityRole


class BanMemberRequest(BaseModel):
    reason: Optional[str] = None


class RemoveMemberRequest(BaseModel):
    reason: Optional[str] = None


class BanResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    community_id: uuid.UUID
    banned_by: uuid.UUID
    username: Optional[str] = None
    reason: Optional[str] = None
    banned_until: datetime
    revoked_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str


class RemoveMemberResponse(BaseModel):
    message: str
    community: CommunityResponse


class BanStatusResponse(BaseModel):
    is_banned: bool
    is_removed: bool = False
    ban: Optional[BanResponse] = None
