


from typing import List
from src.core.dependencies import notification_service_dependency, current_user_dependency
from fastapi import APIRouter
from src.schemas.notification import NotificationResponse


router = APIRouter(
    prefix="/notifications",
    tags= ["Notification"]
)


@router.get("/", response_model=List[NotificationResponse],status_code=200)
async def get_my_notifications(current_user: current_user_dependency,service: notification_service_dependency, skip: int=0, limit: int=20):
    return await service.get_my_notifications(current_user, skip, limit) 


@router.get("/unread-count",status_code=200)
async def get_unread_count(current_user: current_user_dependency,service: notification_service_dependency):
    return await service.get_unread_count(current_user)

@router.patch("/read-all" , status_code=204)
async def mark_all_as_read(current_user: current_user_dependency,service: notification_service_dependency):
    return await service.mark_all_as_read(current_user)

@router.patch("/{id}/read",response_model=NotificationResponse, status_code=200)
async def mark_as_read(current_user: current_user_dependency,service: notification_service_dependency, id: str):
    return await service.mark_as_read(id, current_user)
