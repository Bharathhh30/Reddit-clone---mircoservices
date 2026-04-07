from fastapi import APIRouter
from .post import router as post_router
from .comment import router as comment_router
from .vote import router as vote_router
from .feed import router as feed_router

router = APIRouter(prefix="/v1")
router.include_router(post_router)
router.include_router(comment_router)
router.include_router(vote_router)
router.include_router(feed_router)
