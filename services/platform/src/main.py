import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .consumers.user_consumer import start_user_created_consumer, start_user_updated_consumer
from .consumers.community_consumer import start_community_created_consumer, start_community_updated_consumer
from .consumers.post_consumer import start_post_created_consumer, start_post_updated_consumer
from .consumers.comment_consumer import start_comment_created_consumer
from .consumers.vote_consumer import start_vote_cast_consumer
from .consumers.ban_consumer import (
    start_member_banned_consumer,
    start_member_unbanned_consumer,
    start_member_joined_consumer,
    start_member_left_consumer,
    start_member_removed_consumer,
)
from .consumers.membership_consumer import start_join_approved_consumer, start_role_updated_consumer
from .routers.websocket import router as ws_router
from .routers.search import router as search_router
from .routers.notification import router as notification_router
from .routers.dashboard import router as dashboard_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_CONSUMERS = [
    ("user.created", start_user_created_consumer),
    ("user.updated", start_user_updated_consumer),
    ("community.created", start_community_created_consumer),
    ("community.updated", start_community_updated_consumer),
    ("post.created", start_post_created_consumer),
    ("post.updated", start_post_updated_consumer),
    ("comment.created", start_comment_created_consumer),
    ("vote.cast", start_vote_cast_consumer),
    ("community.member_banned", start_member_banned_consumer),
    ("community.member_unbanned", start_member_unbanned_consumer),
    ("community.member_joined", start_member_joined_consumer),
    ("community.member_left", start_member_left_consumer),
    ("community.member_removed", start_member_removed_consumer),
    ("community.join_approved", start_join_approved_consumer),
    ("community.role_updated", start_role_updated_consumer),
]


@asynccontextmanager
async def lifespan(app: FastAPI):
    tasks = []
    for name, starter in _CONSUMERS:
        task = asyncio.create_task(starter())
        tasks.append(task)
        logger.info(f"Started consumer task: {name}")
    yield
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)
    logger.info("Platform service shut down")


app = FastAPI(title="Platform Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ws_router)
app.include_router(search_router, prefix="/v1")
app.include_router(notification_router, prefix="/v1")
app.include_router(dashboard_router, prefix="/v1")
