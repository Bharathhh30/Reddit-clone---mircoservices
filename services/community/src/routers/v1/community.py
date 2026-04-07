from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from ...database import get_db

from ...core.dependencies import current_user_dependency, community_service_dependency
from ...schemas.community import (
    BanMemberRequest,
    BanResponse,
    BanStatusResponse,
    CommunityCreate,
    CommunityMemberResponse,
    CommunityResponse,
    CommunityUpdate,
    MessageResponse,
    RemoveMemberRequest,
    RemoveMemberResponse,
    UpdateMemberRoleRequest,
)

router = APIRouter(prefix="/communities", tags=["Communities"])


@router.post("/", response_model=CommunityResponse, status_code=201)
async def create_community(
    data: CommunityCreate,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.create_community(data, user.id, user.username, user.avatar_url)


@router.get("/", response_model=List[CommunityResponse])
async def list_communities(service: community_service_dependency):
    return await service.get_all()


@router.post("/health-scores/recalculate")
async def recalculate_health_scores(db: AsyncSession = Depends(get_db)):
    """Recalculate health scores for all communities (admin/internal)."""
    from ...services.health import CommunityHealthService
    svc = CommunityHealthService(db)
    count = await svc.calculate_and_update_all()
    return {"updated": count}


@router.get("/my-memberships", response_model=List[CommunityMemberResponse])
async def my_memberships(
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.get_my_memberships(user.id)


@router.get("/user/{user_id}/community-ids", response_model=List[str])
async def get_user_community_ids(
    user_id: UUID,
    service: community_service_dependency,
):
    """Internal endpoint: returns community IDs for a user (used by content service)."""
    members = await service.get_my_memberships(user_id)
    return [str(m.community_id) for m in members]


@router.get("/private-ids", response_model=List[str])
async def get_private_community_ids_endpoint(
    service: community_service_dependency,
):
    """Internal endpoint: returns all private community IDs (used by content service)."""
    ids = await service.repo.get_private_community_ids()
    return [str(cid) for cid in ids]


@router.get("/by-id/{community_id}", response_model=CommunityResponse)
async def get_community_by_id(
    community_id: UUID,
    service: community_service_dependency,
):
    """Internal endpoint: get community by UUID (used by content service)."""
    community = await service.repo.get_by_id(community_id)
    if not community:
        raise HTTPException(status_code=404, detail="Community not found")
    return community


@router.get("/{slug}", response_model=CommunityResponse)
async def get_community(slug: str, service: community_service_dependency):
    return await service.get_by_slug(slug)


@router.put("/{community_id}", response_model=CommunityResponse)
async def update_community(
    community_id: UUID,
    data: CommunityUpdate,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.update_community(community_id, data, user.id)


@router.delete("/{community_id}", response_model=MessageResponse)
async def delete_community(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    await service.delete_community(community_id, user.id)
    return MessageResponse(message="Community deleted")


@router.post("/{community_id}/join", response_model=CommunityResponse)
async def join_community(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.join_community(community_id, user.id, user.username, user.avatar_url)


@router.delete("/{community_id}/leave", response_model=CommunityResponse)
async def leave_community(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.leave_community(community_id, user.id)


@router.get("/{community_id}/members", response_model=List[CommunityMemberResponse])
async def get_members(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.get_all_members(community_id, user.id)


@router.put("/{community_id}/members/{target_user_id}/role", response_model=CommunityMemberResponse)
async def update_member_role(
    community_id: UUID,
    target_user_id: UUID,
    data: UpdateMemberRoleRequest,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.update_member_role(community_id, target_user_id, data.role, user.id, actor_username=user.username)


@router.post("/{community_id}/members/{target_user_id}/remove", response_model=RemoveMemberResponse)
async def remove_member(
    community_id: UUID,
    target_user_id: UUID,
    data: RemoveMemberRequest,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.remove_member(community_id, target_user_id, user.id, reason=data.reason)


@router.post("/{community_id}/members/{target_user_id}/ban", response_model=BanResponse, status_code=201)
async def ban_member(
    community_id: UUID,
    target_user_id: UUID,
    data: BanMemberRequest,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.ban_member(community_id, target_user_id, user.id, data.reason)


@router.delete("/{community_id}/members/{target_user_id}/ban", response_model=MessageResponse)
async def unban_member(
    community_id: UUID,
    target_user_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    await service.unban_member(community_id, target_user_id, user.id)
    return MessageResponse(message="User unbanned successfully")


@router.get("/{community_id}/members/{user_id}/ban", response_model=BanStatusResponse)
async def get_ban_status(
    community_id: UUID,
    user_id: UUID,
    service: community_service_dependency,
):
    return await service.get_ban_status(community_id, user_id)


@router.get("/{community_id}/banned", response_model=List[BanResponse])
async def get_banned_members(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.get_banned_members(community_id, user.id)


@router.get("/{community_id}/members/{user_id}", response_model=Optional[CommunityMemberResponse])
async def get_member(
    community_id: UUID,
    user_id: UUID,
    service: community_service_dependency,
):
    """Internal service-to-service endpoint — no auth required."""
    return await service.get_member(community_id, user_id)


@router.get("/{community_id}/pending", response_model=List[CommunityMemberResponse])
async def get_pending_requests(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.get_pending_requests(community_id, user.id)


@router.post("/{community_id}/pending/{target_user_id}/approve", response_model=CommunityResponse)
async def approve_request(
    community_id: UUID,
    target_user_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.approve_request(community_id, target_user_id, user.id)


@router.delete("/{community_id}/pending/{target_user_id}/reject", response_model=MessageResponse)
async def reject_request(
    community_id: UUID,
    target_user_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.reject_request(community_id, target_user_id, user.id)
