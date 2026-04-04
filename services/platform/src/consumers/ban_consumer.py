import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update

from ..database import SessionLocal
from ..models.community_ban_record import CommunityBanRecord
from ..models.community_stats import CommunityStats
from ..models.user_stats import UserStats
from ..models.notification import Notification
from ..core.redis import is_processed, mark_processed
from ..core.enums import NotificationType
from ..core.connection_manager import manager
from .base import _run_consumer, parse_dt

logger = logging.getLogger(__name__)


async def _handle_member_banned(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[community.member_banned] already processed {event_id}, skipping")
        return

    community_id = UUID(data["community_id"])
    user_id = UUID(data["user_id"])
    community_name = data.get("community_name", "")
    banned_by = data.get("banned_by", "")
    reason = data.get("reason")

    async with SessionLocal() as db:
        # Deactivate any existing active ban record first
        await db.execute(
            update(CommunityBanRecord)
            .where(
                CommunityBanRecord.community_id == community_id,
                CommunityBanRecord.user_id == user_id,
                CommunityBanRecord.is_active.is_(True),
            )
            .values(is_active=False)
        )
        db.add(CommunityBanRecord(
            community_id=community_id,
            user_id=user_id,
            banned_by=UUID(banned_by) if banned_by else user_id,
            reason=reason,
            banned_until=parse_dt(data["banned_until"]),
            is_active=True,
        ))
        # Create notification for banned user
        db.add(Notification(
            recipient_id=user_id,
            actor_id=UUID(banned_by) if banned_by else user_id,
            notification_type=NotificationType.BANNED_FROM_COMMUNITY.value,
            target_id=community_id,
            target_type="community",
            extra_data={
                "community_name": community_name,
                "reason": reason or "No reason provided",
            },
            created_at=datetime.utcnow(),
        ))
        await db.commit()

    await manager.broadcast(f"user:{user_id}", {
        "type": "notification",
        "notification_type": NotificationType.BANNED_FROM_COMMUNITY.value,
        "community_name": community_name,
    })

    await mark_processed(event_id)
    logger.info(f"[community.member_banned] user {user_id} banned from {community_id}")


async def _handle_member_unbanned(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[community.member_unbanned] already processed {event_id}, skipping")
        return

    community_id = UUID(data["community_id"])
    user_id = UUID(data["user_id"])
    community_name = data.get("community_name", "")
    unbanned_by = data.get("unbanned_by", "")

    async with SessionLocal() as db:
        await db.execute(
            update(CommunityBanRecord)
            .where(
                CommunityBanRecord.community_id == community_id,
                CommunityBanRecord.user_id == user_id,
                CommunityBanRecord.is_active.is_(True),
            )
            .values(is_active=False)
        )
        db.add(Notification(
            recipient_id=user_id,
            actor_id=UUID(unbanned_by) if unbanned_by else user_id,
            notification_type=NotificationType.UNBANNED_FROM_COMMUNITY.value,
            target_id=community_id,
            target_type="community",
            extra_data={"community_name": community_name},
            created_at=datetime.utcnow(),
        ))
        await db.commit()

    await manager.broadcast(f"user:{user_id}", {
        "type": "notification",
        "notification_type": NotificationType.UNBANNED_FROM_COMMUNITY.value,
        "community_name": community_name,
    })

    await mark_processed(event_id)
    logger.info(f"[community.member_unbanned] user {user_id} unbanned from {community_id}")


async def _handle_member_joined(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[community.member_joined] already processed {event_id}, skipping")
        return

    community_id = UUID(data["community_id"])
    user_id = UUID(data["user_id"])

    async with SessionLocal() as db:
        # Increment community member_count
        result = await db.execute(
            select(CommunityStats).where(CommunityStats.community_id == community_id)
        )
        cs = result.scalar_one_or_none()
        if cs:
            cs.member_count += 1
        else:
            db.add(CommunityStats(community_id=community_id, member_count=1))

        # Increment user communities_joined
        result2 = await db.execute(
            select(UserStats).where(UserStats.user_id == user_id)
        )
        us = result2.scalar_one_or_none()
        if us:
            us.communities_joined += 1
        else:
            db.add(UserStats(user_id=user_id, communities_joined=1))

        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[community.member_joined] user {user_id} joined {community_id}")


async def _handle_member_left(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[community.member_left] already processed {event_id}, skipping")
        return

    community_id = UUID(data["community_id"])
    user_id = UUID(data["user_id"])

    async with SessionLocal() as db:
        result = await db.execute(
            select(CommunityStats).where(CommunityStats.community_id == community_id)
        )
        cs = result.scalar_one_or_none()
        if cs and cs.member_count > 0:
            cs.member_count -= 1

        result2 = await db.execute(
            select(UserStats).where(UserStats.user_id == user_id)
        )
        us = result2.scalar_one_or_none()
        if us and us.communities_joined > 0:
            us.communities_joined -= 1

        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[community.member_left] user {user_id} left {community_id}")


async def start_member_banned_consumer() -> None:
    await _run_consumer("community.member_banned", _handle_member_banned, "community.member_banned")


async def start_member_unbanned_consumer() -> None:
    await _run_consumer("community.member_unbanned", _handle_member_unbanned, "community.member_unbanned")


async def start_member_joined_consumer() -> None:
    await _run_consumer("community.member_joined", _handle_member_joined, "community.member_joined")


async def start_member_left_consumer() -> None:
    await _run_consumer("community.member_left", _handle_member_left, "community.member_left")


async def _handle_member_removed(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        return

    user_id = UUID(data["user_id"])
    community_id = UUID(data["community_id"])
    community_name = data.get("community_name", "")
    removed_by = data.get("removed_by", "")
    reason = data.get("reason", "No reason provided")

    async with SessionLocal() as db:
        db.add(Notification(
            recipient_id=user_id,
            actor_id=UUID(removed_by) if removed_by else user_id,
            notification_type=NotificationType.REMOVED_FROM_COMMUNITY.value,
            target_id=community_id,
            target_type="community",
            extra_data={
                "community_name": community_name,
                "reason": reason,
            },
            created_at=datetime.utcnow(),
        ))
        await db.commit()

    await manager.broadcast(f"user:{user_id}", {
        "type": "notification",
        "notification_type": NotificationType.REMOVED_FROM_COMMUNITY.value,
        "community_name": community_name,
    })

    await mark_processed(event_id)
    logger.info(f"[community.member_removed] user {user_id} removed from {community_id}")


async def start_member_removed_consumer() -> None:
    await _run_consumer("community.member_removed", _handle_member_removed, "community.member_removed")
