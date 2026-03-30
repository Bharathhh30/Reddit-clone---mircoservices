

from fastapi import APIRouter
from src.schemas.search import SearchResponse
from src.core.dependencies import search_service_dependency

router = APIRouter(
    prefix="/search",
    tags=["Search"]
)


@router.get("/",response_model=SearchResponse, status_code=200)
async def search(service: search_service_dependency, q: str, search_type: str="all", skip: int= 0, limit:int = 20):
    return await service.search(q, search_type, skip, limit)