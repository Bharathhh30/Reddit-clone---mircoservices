from typing import List
from src.core.dependencies import current_user_dependency, community_service_dependency
from fastapi import APIRouter
from src.schemas.community import CommunityCreate, CommunityResponse, CommunityUpdate, CommunityMemberResponse



router = APIRouter(
    prefix="/communities",
    tags=["Community"]
)


@router.post("/",response_model=CommunityResponse, status_code=201)
async def create_community(user: current_user_dependency, service: community_service_dependency, community: CommunityCreate):
    return await service.create_community(community, user.id) 



@router.get("/",response_model=List[CommunityResponse], status_code=200)
async def list_all_communities(service: community_service_dependency):
    return await service.get_all()

@router.get("/{slug}", response_model=CommunityResponse, status_code=200)
async def get_community_slug(service: community_service_dependency, slug: str):
    return await service.get_by_slug(slug)

@router.put("/{community_id}", response_model=CommunityResponse, status_code=200)
async def update_community(user: current_user_dependency, service: community_service_dependency, community_id: str, update: CommunityUpdate):
    return await service.update_community(community_id, update, user.id)

@router.delete("/{community_id}", status_code=200)
async def delete_community(user: current_user_dependency, service: community_service_dependency, community_id: str):
    return await service.delete_community(community_id, user.id)

@router.post("/{community_id}/join",response_model= CommunityResponse, status_code=200)
async def join_community(user: current_user_dependency, service: community_service_dependency, community_id: str):
    return await service.join_community(community_id, user.id)

@router.delete("/{community_id}/leave", response_model=CommunityResponse, status_code=200)
async def leave_community(user: current_user_dependency, service: community_service_dependency, community_id: str):
    return await service.leave_community(community_id, user.id)

@router.get("/{community_id}/members", response_model= List[CommunityMemberResponse], status_code=200)
async def get_all_members(user: current_user_dependency , service: community_service_dependency, community_id: str):
    return await service.get_all_community_members(community_id, user.id)

