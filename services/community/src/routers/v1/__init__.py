from fastapi import APIRouter
from .community import router as community_router

router = APIRouter(prefix="/v1")
router.include_router(community_router)
