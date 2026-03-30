
from typing import List, Optional

from sqlalchemy import func, select, update

from src.models.notification import Notification

from src.core.enums import NotificationType
from sqlalchemy.ext.asyncio import AsyncSession

class NotificationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_notification(self, recipient_id: str, actor_id: str, notification_type: NotificationType, post_id: Optional[str], comment_id: Optional[str]) -> Notification:
        notification = Notification(
            recipient_id=recipient_id,
            actor_id=actor_id,
            notification_type=notification_type,
            post_id=post_id,
            comment_id=comment_id
        )

        self.db.add(notification)
        await self.db.commit()
        await self.db.refresh(notification)
        return notification

    async def get_by_user(self, user_id: str, skip: int, limit: int) -> List[Notification]:
        result = await self.db.execute(select(Notification).where(Notification.recipient_id == user_id).order_by(Notification.created_at.desc()).offset(skip).limit(limit))
        return result.scalars().all()

    async def get_unread_count(self, user_id: str) -> int:
        result = await self.db.execute(select(func.count()).select_from(Notification).where(Notification.is_read == False, Notification.recipient_id == user_id))
        return result.scalar()

    async def mark_as_read(self, notification_id: str, user_id: str) -> None:
        result = await self.db.execute(select(Notification).where(Notification.id == notification_id, Notification.recipient_id == user_id))
        notification = result.scalar_one_or_none()

        if not notification:
            return None
        
        
        notification.is_read = True
        await self.db.commit()
        await self.db.refresh(notification)

    async def mark_all_as_read(self, user_id: str) -> None:
        await self.db.execute(
            update(Notification)
            .where(Notification.recipient_id == user_id, Notification.is_read == False)
            .values(is_read= True)
        )
        await self.db.commit()