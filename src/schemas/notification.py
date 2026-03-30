


from datetime import datetime

from typing import Optional

from src.core.enums import NotificationType
from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    id: str
    recipient_id: str
    actor_id: str
    notification_type: NotificationType
    post_id: Optional[str] = None
    comment_id: Optional[str] = None
    is_read: bool
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
    