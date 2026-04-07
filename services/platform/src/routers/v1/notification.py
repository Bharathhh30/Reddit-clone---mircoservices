from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_db
from ...core.dependencies import current_user_dependency
from ...services.notification import NotificationService
from ...schemas.notification import NotificationResponse, UnreadCountResponse

router = APIRouter(prefix="/notifications", tags=["Notifications"])

db_dependency = Annotated[AsyncSession, Depends(get_db)]


@router.get("/", response_model=list[NotificationResponse])
async def list_notifications(
    db: db_dependency,
    current_user: current_user_dependency,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[NotificationResponse]:
    service = NotificationService(db)
    return await service.list_notifications(current_user, skip, limit)


@router.get("/unread-count", response_model=UnreadCountResponse)
async def unread_count(
    db: db_dependency,
    current_user: current_user_dependency,
) -> UnreadCountResponse:
    service = NotificationService(db)
    return await service.get_unread_count(current_user)


@router.patch("/read-all", status_code=204)
async def mark_all_read(
    db: db_dependency,
    current_user: current_user_dependency,
) -> None:
    service = NotificationService(db)
    await service.mark_all_as_read(current_user)


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(
    notification_id: UUID,
    db: db_dependency,
    current_user: current_user_dependency,
) -> NotificationResponse:
    service = NotificationService(db)
    return await service.mark_as_read(notification_id, current_user)
