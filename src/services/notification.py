from typing import Optional

from fastapi import HTTPException

from src.models.user import User

from src.core.enums import NotificationType
from src.core.connection_manager import manager
from src.repositories.notification import NotificationRepository
from sqlalchemy.ext.asyncio import AsyncSession


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.notification_repo = NotificationRepository(db)

    async def create_notification(self, recipient_id: str, actor_id: str, notification_type: NotificationType, post_id: Optional[str], comment_id: Optional[str]):
        notification = await self.notification_repo.create_notification(recipient_id, actor_id, notification_type, post_id, comment_id)
        await manager.send_to_user(recipient_id, {
            "event_type": "notification",
            "data": {
                "id": notification.id,
                "notification_type": notification_type.value,
                "actor_id": actor_id,
                "post_id": post_id,
                "comment_id": comment_id,
            }
        })

    async def get_my_notifications(self, current_user: User, skip: int, limit: int):
        return await self.notification_repo.get_by_user(current_user.id, skip, limit)

    async def get_unread_count(self, current_user: User):
        count = await self.notification_repo.get_unread_count(current_user.id)
        return {"unread_count": count}

    async def mark_as_read(self, notification_id: str, current_user: User):
        notification = await self.notification_repo.mark_as_read(notification_id, current_user.id)
        if not notification:
            raise HTTPException(status_code=404, detail="Notification not found")
        return notification

    async def mark_all_as_read(self, current_user: User):
        await self.notification_repo.mark_all_as_read(current_user.id)