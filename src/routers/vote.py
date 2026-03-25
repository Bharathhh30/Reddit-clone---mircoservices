

from fastapi import APIRouter
from src.core.dependencies import current_user_dependency, vote_service_dependency
from src.schemas.vote import VoteCreate

router = APIRouter(
    prefix="/vote",
    tags= ["Vote"]
)

@router.post("/", status_code=200)
async def cast_vote(user: current_user_dependency, service: vote_service_dependency, vote_data: VoteCreate):
    return await service.cast_vote(vote_data, user.id)