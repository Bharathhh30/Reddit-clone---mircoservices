from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict


class UserProfileResponse(BaseModel):
    id: uuid.UUID
    username: str
    name: str
    about: str | None
    avatar_url: str | None
    karma: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UpdateProfileRequest(BaseModel):
    name: str | None = None
    about: str | None = None
    avatar_url: str | None = None


class MessageResponse(BaseModel):
    message: str
