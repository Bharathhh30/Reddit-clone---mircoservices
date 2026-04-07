import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI

from .database import engine, Base
from .routers.v1 import router as v1_router
from .core.rabbitmq import start_user_updated_consumer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Tables are managed by Alembic — skip create_all in production
    logger.info("Content service starting up")
    asyncio.create_task(start_user_updated_consumer())
    yield
    await engine.dispose()
    logger.info("Content service shut down")


app = FastAPI(title="Content Service", lifespan=lifespan)

app.include_router(v1_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
