from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    id: UUID
    notification_type: str
    actor_id: UUID
    actor_username: str | None = None
    target_id: UUID | None
    target_type: str | None
    post_id: UUID | None = None
    extra_data: dict | None = None
    is_read: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class UnreadCountResponse(BaseModel):
    count: int
