from fastapi import FastAPI
from src.core.init_db import init_db
from contextlib import asynccontextmanager
from src.routers.auth import router as auth_router
from src.routers.community import router as community_router
from src.routers.post import router as post_router
from src.routers.comment import router as comment_router
from src.routers.vote import router as vote_router
from src.routers.user import router as user_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(title="Reddit Clone API", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(community_router)
app.include_router(post_router)
app.include_router(comment_router)
app.include_router(vote_router)
app.include_router(user_router)

@app.get("/")
async def welcome():
    return {"message": "welcome to reddit clone"}