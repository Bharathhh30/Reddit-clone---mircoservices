import enum


class CommunityType(str, enum.Enum):
    PUBLIC = "public"
    PRIVATE = "private"


class CommunityRole(str, enum.Enum):
    CREATOR = "creator"
    MODERATOR = "moderator"
    MEMBER = "member"


class MemberStatus(str, enum.Enum):
    ACTIVE = "active"
    PENDING = "pending"
