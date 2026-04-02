from fastapi import APIRouter, status
from ..schemas.vote import VoteCreate, VoteActionResponse
from ..core.dependencies import CurrentUser, VoteServiceDep

router = APIRouter(prefix="/votes", tags=["votes"])


@router.post(
    "/",
    response_model=VoteActionResponse,
    status_code=status.HTTP_200_OK,
)
async def cast_vote(
    data: VoteCreate,
    user_id: CurrentUser,
    svc: VoteServiceDep,
):
    """Cast, flip, or undo a vote. Always returns action + updated vote_score."""
    return await svc.cast_vote(data, user_id)
