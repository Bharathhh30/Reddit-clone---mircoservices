import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select

from ..database import SessionLocal
from ..models.comment_search import CommentSearch
from ..models.community_stats import CommunityStats
from ..models.user_stats import UserStats
from ..models.notification import Notification
from ..core.redis import is_processed, mark_processed
from ..core.enums import NotificationType
from ..core.connection_manager import manager
from .base import _run_consumer, parse_dt

logger = logging.getLogger(__name__)


async def _handle_comment_created(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[comment.created] already processed {event_id}, skipping")
        return

    comment_id = UUID(data["comment_id"])
    post_id = UUID(data["post_id"])
    author_id = UUID(data["author_id"])
    post_author_id = UUID(data["post_author_id"])
    community_id = UUID(data["community_id"])
    parent_author_id_raw = data.get("parent_author_id")

    created_notifications: list[tuple[UUID, str]] = []  # (recipient_id, notif_type)

    async with SessionLocal() as db:
        result = await db.execute(
            select(CommentSearch).where(CommentSearch.comment_id == comment_id)
        )
        if not result.scalar_one_or_none():
            db.add(CommentSearch(
                comment_id=comment_id,
                body=data["body"],
                post_id=post_id,
                post_title=data.get("post_title", ""),
                author_id=author_id,
                community_id=community_id,
                created_at=parse_dt(data["created_at"]),
            ))

        result2 = await db.execute(
            select(CommunityStats).where(CommunityStats.community_id == community_id)
        )
        cs = result2.scalar_one_or_none()
        if cs:
            cs.comment_count += 1
        else:
            db.add(CommunityStats(community_id=community_id, comment_count=1))

        result3 = await db.execute(select(UserStats).where(UserStats.user_id == author_id))
        us = result3.scalar_one_or_none()
        if us:
            us.comment_count += 1
        else:
            db.add(UserStats(user_id=author_id, comment_count=1))

        if author_id != post_author_id:
            db.add(Notification(
                recipient_id=post_author_id,
                actor_id=author_id,
                notification_type=NotificationType.COMMENT_ON_POST.value,
                target_id=comment_id,
                target_type="comment",
                created_at=datetime.now(timezone.utc),
            ))
            created_notifications.append((post_author_id, NotificationType.COMMENT_ON_POST.value))

        if parent_author_id_raw:
            parent_author_id = UUID(parent_author_id_raw)
            if parent_author_id != author_id:
                db.add(Notification(
                    recipient_id=parent_author_id,
                    actor_id=author_id,
                    notification_type=NotificationType.REPLY_TO_COMMENT.value,
                    target_id=comment_id,
                    target_type="comment",
                    created_at=datetime.now(timezone.utc),
                ))
                created_notifications.append((parent_author_id, NotificationType.REPLY_TO_COMMENT.value))

        await db.commit()

    # WS: new_comment broadcast
    await manager.broadcast(f"post:{post_id}", {
        "type": "new_comment",
        "comment_id": str(comment_id),
        "post_id": str(post_id),
        "author_id": str(author_id),
        "body": data["body"][:200],  # preview
    })

    # WS: notification push per recipient
    for recipient_id, notif_type in created_notifications:
        await manager.broadcast(f"user:{recipient_id}", {
            "type": "notification",
            "notification_type": notif_type,
            "actor_id": str(author_id),
            "target_id": str(comment_id),
            "target_type": "comment",
        })

    await mark_processed(event_id)
    logger.info(f"[comment.created] processed comment {data['comment_id']}")


async def start_comment_created_consumer() -> None:
    await _run_consumer("comment.created", _handle_comment_created, "comment.created")



async def _handle_comment_created(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        logger.info(f"[comment.created] already processed {event_id}, skipping")
        return

    comment_id = UUID(data["comment_id"])
    post_id = UUID(data["post_id"])
    author_id = UUID(data["author_id"])
    post_author_id = UUID(data["post_author_id"])
    community_id = UUID(data["community_id"])
    parent_author_id_raw = data.get("parent_author_id")

    async with SessionLocal() as db:
        # Upsert comment_search
        result = await db.execute(
            select(CommentSearch).where(CommentSearch.comment_id == comment_id)
        )
        if not result.scalar_one_or_none():
            db.add(CommentSearch(
                comment_id=comment_id,
                body=data["body"],
                post_id=post_id,
                post_title=data.get("post_title", ""),
                author_id=author_id,
                community_id=community_id,
                created_at=parse_dt(data["created_at"]),
            ))

        # Increment community comment_count
        result2 = await db.execute(
            select(CommunityStats).where(CommunityStats.community_id == community_id)
        )
        cs = result2.scalar_one_or_none()
        if cs:
            cs.comment_count += 1
        else:
            db.add(CommunityStats(community_id=community_id, comment_count=1))

        # Increment user comment_count
        result3 = await db.execute(
            select(UserStats).where(UserStats.user_id == author_id)
        )
        us = result3.scalar_one_or_none()
        if us:
            us.comment_count += 1
        else:
            db.add(UserStats(user_id=author_id, comment_count=1))

        # Notification: COMMENT_ON_POST
        if author_id != post_author_id:
            db.add(Notification(
                recipient_id=post_author_id,
                actor_id=author_id,
                notification_type=NotificationType.COMMENT_ON_POST.value,
                target_id=comment_id,
                target_type="comment",
                created_at=datetime.now(timezone.utc),
            ))

        # Notification: REPLY_TO_COMMENT
        if parent_author_id_raw:
            parent_author_id = UUID(parent_author_id_raw)
            if parent_author_id != author_id:
                db.add(Notification(
                    recipient_id=parent_author_id,
                    actor_id=author_id,
                    notification_type=NotificationType.REPLY_TO_COMMENT.value,
                    target_id=comment_id,
                    target_type="comment",
                    created_at=datetime.now(timezone.utc),
                ))

        await db.commit()

    await mark_processed(event_id)
    logger.info(f"[comment.created] processed comment {data['comment_id']}")


async def start_comment_created_consumer() -> None:
    await _run_consumer("comment.created", _handle_comment_created, "comment.created")



async def start_comment_created_consumer() -> None:
    await _run_consumer("comment.created", _handle_comment_created, "comment.created")
