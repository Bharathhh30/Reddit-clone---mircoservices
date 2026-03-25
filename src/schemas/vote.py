

from pydantic import BaseModel

from src.core.enums import VoteType, VoteValue


class VoteCreate(BaseModel):
    target_id: str
    target_type: VoteType
    value: VoteValue


class VoteResponse(BaseModel):
    id: str
    user_id: str
    target_id: str
    target_type: VoteType
    value: VoteValue

    class Config:
        from_attributes = True