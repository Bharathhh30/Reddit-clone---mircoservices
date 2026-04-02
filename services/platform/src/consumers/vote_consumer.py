import asyncio
import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from ..database import SessionLocal
from ..models.user_stats import UserStats
from ..models.post_search import PostSearch
from ..models.comment_search import CommentSearch
from ..models.notification import Notification
from ..core.redis import is_processed, mark_processed
from ..core.enums import NotificationType
from ..core.connection_manager import manager
from .base import _run_consumer

logger = logging.getLogger(__name__)

# Debounce: (target_id, voter_id) -> asyncio.Task
_pending_votes: dict[tuple, asyncio.Task] = {}


async def _handle_vote_cast(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[vote.cast] already processed {event_id}, skipping")
        return

    action = data["action"]
    target_id = UUID(data["target_id"])
    target_type = data["target_type"]
    voter_id = data["voter_id"]
    target_author_id = UUID(data["target_author_id"])
    value = data["value"]  # 1 or -1

    community_id: UUID | None = None
    post_id_for_broadcast: UUID | None = None

    async with SessionLocal() as db:
        # Update karma on target author
        result = await db.execute(select(UserStats).where(UserStats.user_id == target_author_id))
        us = result.scalar_one_or_none()
        if us:
            if action == "created":
                us.karma += value
            elif action == "removed":
                us.karma -= value
            elif action == "flipped":
                # old vote cancelled, new vote applied — net delta = 2 * new value
                us.karma += 2 * value

        # Look up community_id + post_id for WS broadcast
        if target_type == "post":
            post_id_for_broadcast = target_id
            ps_result = await db.execute(
                select(PostSearch).where(PostSearch.post_id == target_id)
            )
            ps = ps_result.scalar_one_or_none()
            if ps:
                community_id = ps.community_id
        else:
            cs_result = await db.execute(
                select(CommentSearch).where(CommentSearch.comment_id == target_id)
            )
            cs = cs_result.scalar_one_or_none()
            if cs:
                post_id_for_broadcast = cs.post_id
                community_id = cs.community_id

        await db.commit()

    # WS vote_update broadcasts
    vote_payload = {
        "type": "vote_update",
        "target_id": str(target_id),
        "target_type": target_type,
        "action": action,
        "value": value,
    }
    if post_id_for_broadcast:
        await manager.broadcast(f"post:{post_id_for_broadcast}", vote_payload)
    if community_id and target_type == "post":
        await manager.broadcast(f"community:{community_id}", vote_payload)

    # Notification with 2s debounce (only upvotes on created action)
    if action == "created" and value == 1:
        debounce_key = (str(target_id), voter_id)
        existing = _pending_votes.get(debounce_key)
        if existing and not existing.done():
            existing.cancel()

        async def _send_notification() -> None:
            await asyncio.sleep(2)
            if voter_id == str(target_author_id):
                _pending_votes.pop(debounce_key, None)
                return
            notif_type = (
                NotificationType.UPVOTE_ON_POST
                if target_type == "post"
                else NotificationType.UPVOTE_ON_COMMENT
            )
            async with SessionLocal() as db2:
                db2.add(Notification(
                    recipient_id=target_author_id,
                    actor_id=UUID(voter_id),
                    notification_type=notif_type.value,
                    target_id=target_id,
                    target_type=target_type,
                    created_at=datetime.now(timezone.utc),
                ))
                await db2.commit()
            await manager.broadcast(f"user:{target_author_id}", {
                "type": "notification",
                "notification_type": notif_type.value,
                "actor_id": voter_id,
                "target_id": str(target_id),
                "target_type": target_type,
            })
            _pending_votes.pop(debounce_key, None)
            logger.info(f"[vote.cast] upvote notification sent for target {target_id}")

        _pending_votes[debounce_key] = asyncio.create_task(_send_notification())

    await mark_processed(event_id)
    logger.info(f"[vote.cast] processed action={action} target={data['target_id']}")


async def start_vote_cast_consumer() -> None:
    await _run_consumer("vote.cast", _handle_vote_cast, "vote.cast")


# Debounce: (target_id, voter_id) -> asyncio.Task
_pending_votes: dict[tuple, asyncio.Task] = {}


async def _handle_vote_cast(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[vote.cast] already processed {event_id}, skipping")
        return

    action = data["action"]
    target_author_id = UUID(data["target_author_id"])
    value = data["value"]  # 1 (UPVOTE) or -1 (DOWNVOTE)

    async with SessionLocal() as db:
        # Update target author karma: +value on created, -value on removed, delta on flipped
        result = await db.execute(
            select(UserStats).where(UserStats.user_id == target_author_id)
        )
        us = result.scalar_one_or_none()
        if us:
            if action == "created":
                us.karma += value
            elif action == "removed":
                us.karma -= value
            # "flipped": old value cancelled, new applied — net delta is 2*new_value
            elif action == "flipped":
                us.karma += 2 * value
        await db.commit()

    # Notification: only action=created + UPVOTE (value=1), with 2s debounce
    if action == "created" and value == 1:
        target_id = data["target_id"]
        voter_id = data["voter_id"]
        target_type = data["target_type"]
        debounce_key = (target_id, voter_id)

        existing = _pending_votes.get(debounce_key)
        if existing and not existing.done():
            existing.cancel()

        async def _send_notification() -> None:
            await asyncio.sleep(2)
            async with SessionLocal() as db2:
                # Avoid self-notification
                if voter_id == data["target_author_id"]:
                    return
                notif_type = (
                    NotificationType.UPVOTE_ON_POST
                    if target_type == "post"
                    else NotificationType.UPVOTE_ON_COMMENT
                )
                db2.add(Notification(
                    recipient_id=target_author_id,
                    actor_id=UUID(voter_id),
                    notification_type=notif_type.value,
                    target_id=UUID(target_id),
                    target_type=target_type,
                    created_at=datetime.now(timezone.utc),
                ))
                await db2.commit()
            _pending_votes.pop(debounce_key, None)
            logger.info(f"[vote.cast] notification sent for target {target_id}")

        _pending_votes[debounce_key] = asyncio.create_task(_send_notification())

    await mark_processed(event_id)
    logger.info(f"[vote.cast] processed action={action} target={data['target_id']}")


async def start_vote_cast_consumer() -> None:
    await _run_consumer("vote.cast", _handle_vote_cast, "vote.cast")
