from fastapi import APIRouter
from .search import router as search_router
from .notification import router as notification_router
from .dashboard import router as dashboard_router

router = APIRouter(prefix="/v1")
router.include_router(search_router)
router.include_router(notification_router)
router.include_router(dashboard_router)
