from app.core.config import settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase


SQLALCHEMY_DATABASE_URL = settings.DATABASE_URL


connect_args = {}

if "sqlite" in settings.DATABASE_URL:
    connect_args = {"check_same_thread": False}


engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args=connect_args
)


SessionLocal = sessionmaker(
    autoflush=False,
    autocommit=False,
    bind=engine
)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()