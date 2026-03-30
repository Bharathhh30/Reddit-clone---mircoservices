import enum

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    MODERATOR = "moderator"
    MEMBER = "member"


class CommunityType(str, enum.Enum):
    PUBLIC = "public"
    PRIVATE = "private"


class CommunityRole(str, enum.Enum):
    CREATOR = "creator"
    MODERATOR = "moderator"
    MEMBER = "member"


class PostType(str, enum.Enum):
    TEXT = "text"
    IMAGE = "image"
    LINK = "link"


class VoteType(str, enum.Enum):
    POST = "post"
    COMMENT = "comment"

class VoteValue(int, enum.Enum):
    UPVOTE = 1
    DOWNVOTE = -1

class TokenPurpose(str, enum.Enum):
    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"


class Subject(str, enum.Enum):
    EMAIL_SUBJECT = "Email Verification"
    PASSWORD_SUBJECT = "Password Reset"

class NotificationType(str, enum.Enum):
    COMMENT_ON_POST = "comment_on_post"
    REPLY_TO_COMMENT = "reply_to_comment"