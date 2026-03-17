from fastapi import FastAPI
from app.database import Base,engine
from contextlib import asynccontextmanager



@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all())
    yield

app = FastAPI(title="Reddit Clone API", lifespan=lifespan)

@app.get("/")
async def welcome():
    return {"message": "welcome to reddit clone"}