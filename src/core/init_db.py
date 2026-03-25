from src.database import Base, engine
import src.models  

async def init_db() -> None:
    """Create all database tables if they don't already exist."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
