from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.notification import NotificationRepository
from ..schemas.notification import NotificationResponse, UnreadCountResponse


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.repo = NotificationRepository(db)

    async def list_notifications(
        self, user_id: UUID, skip: int, limit: int
    ) -> list[NotificationResponse]:
        rows = await self.repo.list_for_user(user_id, skip, limit)
        return [NotificationResponse.model_validate(r) for r in rows]

    async def get_unread_count(self, user_id: UUID) -> UnreadCountResponse:
        count = await self.repo.get_unread_count(user_id)
        return UnreadCountResponse(count=count)

    async def mark_as_read(self, notification_id: UUID, user_id: UUID) -> NotificationResponse:
        notif = await self.repo.mark_as_read(notification_id, user_id)
        if not notif:
            raise HTTPException(status_code=404, detail="Notification not found")
        return NotificationResponse.model_validate(notif)

    async def mark_all_as_read(self, user_id: UUID) -> None:
        await self.repo.mark_all_as_read(user_id)
