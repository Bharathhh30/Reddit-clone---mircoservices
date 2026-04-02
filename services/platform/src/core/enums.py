import enum


class NotificationType(str, enum.Enum):
    COMMENT_ON_POST = "COMMENT_ON_POST"
    REPLY_TO_COMMENT = "REPLY_TO_COMMENT"
    UPVOTE_ON_POST = "UPVOTE_ON_POST"
    UPVOTE_ON_COMMENT = "UPVOTE_ON_COMMENT"


class VoteTarget(str, enum.Enum):
    POST = "post"
    COMMENT = "comment"
