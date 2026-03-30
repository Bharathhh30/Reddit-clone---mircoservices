from fastapi import APIRouter

from src.core.dependencies import current_user_dependency, dashboard_service_dependency
from src.schemas.dashboard import (
    AdminDashboardResponse,
    MemberDashboardResponse,
    ModeratorDashboardResponse,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/admin", response_model=AdminDashboardResponse)
async def admin_dashboard(
    service: dashboard_service_dependency,
    current_user: current_user_dependency
):
    return await service.get_admin_dashboard(current_user)


@router.get("/moderator/{community_id}", response_model=ModeratorDashboardResponse)
async def moderator_dashboard(
    service: dashboard_service_dependency,
    current_user: current_user_dependency,
    community_id: str,
):
    return await service.get_moderator_dashboard(community_id, current_user)


@router.get("/me", response_model=MemberDashboardResponse)
async def member_dashboard(
    service: dashboard_service_dependency,
    current_user: current_user_dependency
):
    return await service.get_member_dashboard(current_user)