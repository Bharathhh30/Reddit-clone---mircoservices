import logging
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import SessionLocal
from ..models.user_search import UserSearch
from ..models.user_stats import UserStats
from ..core.redis import is_processed, mark_processed
from .base import _run_consumer, parse_dt

logger = logging.getLogger(__name__)


async def _handle_user_created(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[user.created] already processed {event_id}, skipping")
        return

    user_id = UUID(data["user_id"])
    async with SessionLocal() as db:
        # Upsert user_search
        result = await db.execute(select(UserSearch).where(UserSearch.user_id == user_id))
        row = result.scalar_one_or_none()
        if not row:
            db.add(UserSearch(
                user_id=user_id,
                username=data["username"],
                name=data.get("name"),
                email=data.get("email"),
                avatar_url=data.get("avatar_url"),
                about=data.get("about"),
                karma=data.get("karma", 0),
                role=data.get("role", "USER"),
                created_at=parse_dt(data["created_at"]),
            ))

        # Upsert user_stats
        result2 = await db.execute(select(UserStats).where(UserStats.user_id == user_id))
        row2 = result2.scalar_one_or_none()
        if not row2:
            db.add(UserStats(user_id=user_id))

        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[user.created] processed user {data['username']}")


async def _handle_user_updated(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[user.updated] already processed {event_id}, skipping")
        return

    user_id = UUID(data["user_id"])
    async with SessionLocal() as db:
        await db.execute(
            update(UserSearch)
            .where(UserSearch.user_id == user_id)
            .values(
                username=data["username"],
                name=data.get("name"),
                avatar_url=data.get("avatar_url"),
                about=data.get("about"),
            )
        )
        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[user.updated] processed user {data['user_id']}")


async def start_user_created_consumer() -> None:
    await _run_consumer("user.created", _handle_user_created, "user.created")


async def start_user_updated_consumer() -> None:
    await _run_consumer("user.updated", _handle_user_updated, "user.updated")
