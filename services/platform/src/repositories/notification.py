from uuid import UUID

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.notification import Notification
from ..models.user_search import UserSearch


class NotificationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_for_user(
        self, user_id: UUID, skip: int, limit: int
    ) -> list[dict]:
        stmt = (
            select(Notification, UserSearch.username.label("actor_username"))
            .outerjoin(UserSearch, Notification.actor_id == UserSearch.user_id)
            .where(Notification.recipient_id == user_id)
            .order_by(Notification.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        rows = result.all()
        out = []
        for notif, actor_username in rows:
            d = {
                "id": notif.id,
                "notification_type": notif.notification_type,
                "actor_id": notif.actor_id,
                "actor_username": actor_username,
                "target_id": notif.target_id,
                "target_type": notif.target_type,
                "post_id": notif.post_id,
                "extra_data": notif.extra_data,
                "is_read": notif.is_read,
                "created_at": notif.created_at,
            }
            out.append(d)
        return out

    async def get_unread_count(self, user_id: UUID) -> int:
        stmt = select(func.count()).where(
            Notification.recipient_id == user_id,
            Notification.is_read.is_(False),
        )
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def get_by_id(self, notification_id: UUID) -> Notification | None:
        result = await self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        return result.scalar_one_or_none()

    async def mark_as_read(self, notification_id: UUID, user_id: UUID) -> Notification | None:
        notif = await self.get_by_id(notification_id)
        if not notif or notif.recipient_id != user_id:
            return None
        notif.is_read = True
        await self.db.commit()
        return notif

    async def mark_all_as_read(self, user_id: UUID) -> None:
        await self.db.execute(
            update(Notification)
            .where(
                Notification.recipient_id == user_id,
                Notification.is_read.is_(False),
            )
            .values(is_read=True)
        )
        await self.db.commit()
