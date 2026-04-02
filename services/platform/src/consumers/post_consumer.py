import logging
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import SessionLocal
from ..models.post_search import PostSearch
from ..models.community_stats import CommunityStats
from ..models.user_stats import UserStats
from ..core.redis import is_processed, mark_processed
from ..core.connection_manager import manager
from .base import _run_consumer, parse_dt

logger = logging.getLogger(__name__)


async def _handle_post_created(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[post.created] already processed {event_id}, skipping")
        return

    post_id = UUID(data["post_id"])
    community_id = UUID(data["community_id"])
    author_id = UUID(data["author_id"])

    async with SessionLocal() as db:
        result = await db.execute(select(PostSearch).where(PostSearch.post_id == post_id))
        if not result.scalar_one_or_none():
            db.add(PostSearch(
                post_id=post_id,
                title=data["title"],
                body=data.get("body"),
                post_type=data.get("post_type", "TEXT"),
                author_id=author_id,
                community_id=community_id,
                created_at=parse_dt(data["created_at"]),
            ))

        result2 = await db.execute(
            select(CommunityStats).where(CommunityStats.community_id == community_id)
        )
        cs = result2.scalar_one_or_none()
        if cs:
            cs.post_count += 1
        else:
            db.add(CommunityStats(community_id=community_id, post_count=1))

        result3 = await db.execute(select(UserStats).where(UserStats.user_id == author_id))
        us = result3.scalar_one_or_none()
        if us:
            us.post_count += 1
        else:
            db.add(UserStats(user_id=author_id, post_count=1))

        await db.commit()

    ws_payload = {
        "type": "new_post",
        "post_id": str(post_id),
        "title": data["title"],
        "post_type": data.get("post_type", "TEXT"),
        "author_id": str(author_id),
        "community_id": str(community_id),
    }
    await manager.broadcast("feed", ws_payload)
    await manager.broadcast(f"community:{community_id}", ws_payload)

    await mark_processed(event_id)
    logger.info(f"[post.created] processed post {data['post_id']}")


async def _handle_post_updated(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[post.updated] already processed {event_id}, skipping")
        return

    post_id = UUID(data["post_id"])
    async with SessionLocal() as db:
        await db.execute(
            update(PostSearch)
            .where(PostSearch.post_id == post_id)
            .values(
                title=data["title"],
                body=data.get("body"),
            )
        )
        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[post.updated] processed post {data['post_id']}")


async def start_post_created_consumer() -> None:
    await _run_consumer("post.created", _handle_post_created, "post.created")


async def start_post_updated_consumer() -> None:
    await _run_consumer("post.updated", _handle_post_updated, "post.updated")



async def start_post_created_consumer() -> None:
    await _run_consumer("post.created", _handle_post_created, "post.created")


async def start_post_updated_consumer() -> None:
    await _run_consumer("post.updated", _handle_post_updated, "post.updated")
