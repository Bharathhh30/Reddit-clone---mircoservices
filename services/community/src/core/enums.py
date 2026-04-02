import enum


class CommunityType(str, enum.Enum):
    PUBLIC = "public"
    PRIVATE = "private"


class CommunityRole(str, enum.Enum):
    CREATOR = "creator"
    MODERATOR = "moderator"
    MEMBER = "member"
