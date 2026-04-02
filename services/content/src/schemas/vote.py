import uuid
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel
from ..core.enums import VoteType, VoteValue


class VoteCreate(BaseModel):
    target_id: uuid.UUID
    target_type: VoteType
    value: VoteValue


class VoteResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    target_id: uuid.UUID
    target_type: VoteType
    value: VoteValue
    created_at: datetime

    model_config = {"from_attributes": True}


class VoteActionResponse(BaseModel):
    """Returned on every cast_vote call so the caller always sees the updated score."""
    action: Literal["created", "removed", "flipped"]
    vote_score: int
    vote: Optional[VoteResponse] = None  # None when vote was removed (undo)
