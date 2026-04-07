from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_db
from ...core.dependencies import current_user_dependency
from ...services.dashboard import DashboardService
from ...schemas.dashboard import AdminDashboardResponse, ModeratorDashboardResponse, MeDashboardResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])

db_dependency = Annotated[AsyncSession, Depends(get_db)]


@router.get("/admin", response_model=AdminDashboardResponse)
async def admin_dashboard(
    db: db_dependency,
    current_user: current_user_dependency,
) -> AdminDashboardResponse:
    service = DashboardService(db)
    return await service.get_admin_dashboard(current_user)


@router.get("/moderator/{community_id}", response_model=ModeratorDashboardResponse)
async def moderator_dashboard(
    community_id: UUID,
    db: db_dependency,
    current_user: current_user_dependency,
) -> ModeratorDashboardResponse:
    service = DashboardService(db)
    return await service.get_moderator_dashboard(community_id, current_user)


@router.get("/me", response_model=MeDashboardResponse)
async def me_dashboard(
    db: db_dependency,
    current_user: current_user_dependency,
) -> MeDashboardResponse:
    service = DashboardService(db)
    return await service.get_me_dashboard(current_user)
