from fastapi import FastAPI
from contextlib import asynccontextmanager

from src.jobs.scheduler import start_scheduler, stop_scheduler
from src.routers.auth import router as auth_router
from src.routers.community import router as community_router
from src.routers.post import router as post_router
from src.routers.comment import router as comment_router
from src.routers.vote import router as vote_router
from src.routers.user import router as user_router
from src.routers.websocket import router as websocket_router
from src.routers.search import router as search_router
from src.routers.notification import router as notification_router
from src.routers.dashboard import router as dashboard_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()

app = FastAPI(title="Reddit Clone API", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(community_router)
app.include_router(post_router)
app.include_router(comment_router)
app.include_router(vote_router)
app.include_router(user_router)
app.include_router(websocket_router)
app.include_router(search_router)
app.include_router(notification_router)
app.include_router(dashboard_router)


@app.get("/")
async def welcome():
    return {"message": "welcome to reddit clone"}