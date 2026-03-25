import asyncio
from src.database import engine


async def check_tables():
    async with engine.connect() as conn:
        result = await conn.run_sync(
            lambda sync_conn: sync_conn.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type='table';"
            ).fetchall()
        )

        print("Tables in database:")
        for row in result:
            print(row[0])