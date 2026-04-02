from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter

from ..core.dependencies import current_user_dependency, community_service_dependency
from ..schemas.community import (
    BanMemberRequest,
    BanResponse,
    BanStatusResponse,
    CommunityCreate,
    CommunityMemberResponse,
    CommunityResponse,
    CommunityUpdate,
    MessageResponse,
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
    return await service.create_community(data, user)


@router.get("/", response_model=List[CommunityResponse])
async def list_communities(service: community_service_dependency):
    return await service.get_all()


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
    return await service.update_community(community_id, data, user)


@router.delete("/{community_id}", response_model=MessageResponse)
async def delete_community(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    await service.delete_community(community_id, user)
    return MessageResponse(message="Community deleted")


@router.post("/{community_id}/join", response_model=CommunityResponse)
async def join_community(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.join_community(community_id, user)


@router.delete("/{community_id}/leave", response_model=CommunityResponse)
async def leave_community(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.leave_community(community_id, user)


@router.get("/{community_id}/members", response_model=List[CommunityMemberResponse])
async def get_members(
    community_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.get_all_members(community_id, user)


@router.put("/{community_id}/members/{target_user_id}/role", response_model=CommunityMemberResponse)
async def update_member_role(
    community_id: UUID,
    target_user_id: UUID,
    data: UpdateMemberRoleRequest,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.update_member_role(community_id, target_user_id, data.role, user)


@router.delete("/{community_id}/members/{target_user_id}", response_model=RemoveMemberResponse)
async def remove_member(
    community_id: UUID,
    target_user_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.remove_member(community_id, target_user_id, user)


@router.post("/{community_id}/members/{target_user_id}/ban", response_model=BanResponse, status_code=201)
async def ban_member(
    community_id: UUID,
    target_user_id: UUID,
    data: BanMemberRequest,
    user: current_user_dependency,
    service: community_service_dependency,
):
    return await service.ban_member(community_id, target_user_id, user, data.reason)


@router.delete("/{community_id}/members/{target_user_id}/ban", response_model=MessageResponse)
async def unban_member(
    community_id: UUID,
    target_user_id: UUID,
    user: current_user_dependency,
    service: community_service_dependency,
):
    await service.unban_member(community_id, target_user_id, user)
    return MessageResponse(message="User unbanned successfully")


@router.get("/{community_id}/members/{user_id}/ban", response_model=BanStatusResponse)
async def get_ban_status(
    community_id: UUID,
    user_id: UUID,
    service: community_service_dependency,
):
    return await service.get_ban_status(community_id, user_id)


@router.get("/{community_id}/members/{user_id}", response_model=Optional[CommunityMemberResponse])
async def get_member(
    community_id: UUID,
    user_id: UUID,
    service: community_service_dependency,
):
    """Internal service-to-service endpoint — no auth required."""
    return await service.get_member(community_id, user_id)
