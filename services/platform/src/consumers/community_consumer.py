import logging
from uuid import UUID

from sqlalchemy import select, update

from ..database import SessionLocal
from ..models.community_search import CommunitySearch
from ..models.community_stats import CommunityStats
from ..models.user_stats import UserStats
from ..core.redis import is_processed, mark_processed
from .base import _run_consumer, parse_dt

logger = logging.getLogger(__name__)


async def _handle_community_created(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[community.created] already processed {event_id}, skipping")
        return

    community_id = UUID(data["community_id"])
    creator_id = UUID(data["creator_id"])

    async with SessionLocal() as db:
        result = await db.execute(
            select(CommunitySearch).where(CommunitySearch.community_id == community_id)
        )
        if not result.scalar_one_or_none():
            db.add(CommunitySearch(
                community_id=community_id,
                name=data["name"],
                slug=data["slug"],
                description=data.get("description"),
                community_type=data.get("type", "PUBLIC"),
                creator_id=creator_id,
                created_at=parse_dt(data["created_at"]),
            ))

        result2 = await db.execute(
            select(CommunityStats).where(CommunityStats.community_id == community_id)
        )
        if not result2.scalar_one_or_none():
            db.add(CommunityStats(community_id=community_id))

        # Creator auto-joins — increment their communities_joined
        result3 = await db.execute(select(UserStats).where(UserStats.user_id == creator_id))
        us = result3.scalar_one_or_none()
        if us:
            us.communities_joined += 1

        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[community.created] processed {data['name']}")


async def _handle_community_updated(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[community.updated] already processed {event_id}, skipping")
        return

    community_id = UUID(data["community_id"])
    async with SessionLocal() as db:
        await db.execute(
            update(CommunitySearch)
            .where(CommunitySearch.community_id == community_id)
            .values(
                name=data["name"],
                slug=data["slug"],
                description=data.get("description"),
            )
        )
        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[community.updated] processed {data['community_id']}")


async def start_community_created_consumer() -> None:
    await _run_consumer("community.created", _handle_community_created, "community.created")


async def start_community_updated_consumer() -> None:
    await _run_consumer("community.updated", _handle_community_updated, "community.updated")
