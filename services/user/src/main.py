import asyncio
import logging
from fastapi import FastAPI

logging.basicConfig(level=logging.INFO)
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware
from .routers.user import router as user_router
from .core.rabbitmq import start_user_registered_consumer


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(start_user_registered_consumer())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

app = FastAPI(title="User Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_router)
