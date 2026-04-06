import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.community import router as community_router
from .core.consumer import start_post_created_consumer, start_user_updated_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    consumer_task = asyncio.create_task(start_post_created_consumer())
    user_updated_task = asyncio.create_task(start_user_updated_consumer())
    logger.info("Started post.created consumer task")
    logger.info("Started user.updated consumer task")
    yield
    consumer_task.cancel()
    user_updated_task.cancel()
    try:
        await consumer_task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="Community Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(community_router, prefix="/v1")
