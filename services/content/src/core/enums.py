import enum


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
