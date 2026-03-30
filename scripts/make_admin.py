

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import update
from src.database import SessionLocal
from src.models.user import User


async def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/make_admin.py <username>")
        sys.exit(1)

    username = sys.argv[1]
    async with SessionLocal() as db:
        result = await db.execute(update(User).where(User.username == username).values(role="admin"))
        await db.commit()
        if result.rowcount == 0:
            print(f"User '{username}' not found")
        else:
            print(f"'{username}' is now admin")


asyncio.run(main())
