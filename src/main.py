from fastapi import FastAPI
from src.database import Base,engine
from contextlib import asynccontextmanager
from src.routers.auth import router as auth_router



@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(title="Reddit Clone API", lifespan=lifespan)
app.include_router(auth_router)
@app.get("/")
async def welcome():
    return {"message": "welcome to reddit clone"}