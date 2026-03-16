from fastapi import FastAPI
from app.database import Base,engine
from contextlib import asynccontextmanager



@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="Reddit Clone API", lifespan=lifespan)

@app.get("/")
async def welcome():
    return {"message": "welcome to reddit clone"}