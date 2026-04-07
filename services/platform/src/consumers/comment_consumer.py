import logging
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, distinct

from ..database import SessionLocal
from ..models.comment_search import CommentSearch
from ..models.community_stats import CommunityStats
from ..models.user_stats import UserStats
from ..models.user_search import UserSearch
from ..models.notification import Notification
from ..core.redis import is_processed, mark_processed
from ..core.enums import NotificationType
from ..core.connection_manager import manager
from .base import _run_consumer, parse_dt

logger = logging.getLogger(__name__)


async def _handle_comment_created(data: dict) -> None:
    event_id = data["event_id"]
    logger.info(f"[comment.created] ▶ received event {event_id}, post={data.get('post_id')}, author={data.get('author_id')}")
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
    notified_ids: set[UUID] = {author_id}  # don't notify the commenter

    # Look up author username for WS payload
    author_username = "someone"

    async with SessionLocal() as db:
        # Insert comment into search table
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

        # Update stats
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

        # Get author username
        us_result = await db.execute(
            select(UserSearch.username).where(UserSearch.user_id == author_id)
        )
        row = us_result.scalar_one_or_none()
        if row:
            author_username = row

        # Notify parent comment author first (reply takes priority)
        if parent_author_id_raw:
            parent_author_id = UUID(parent_author_id_raw)
            if parent_author_id not in notified_ids:
                db.add(Notification(
                    recipient_id=parent_author_id,
                    actor_id=author_id,
                    notification_type=NotificationType.REPLY_TO_COMMENT.value,
                    target_id=comment_id,
                    target_type="comment",
                    post_id=post_id,
                    created_at=datetime.utcnow(),
                ))
                created_notifications.append((parent_author_id, NotificationType.REPLY_TO_COMMENT.value))
                notified_ids.add(parent_author_id)

        # Notify @mentioned users (before generic post/commenter notifications
        # so an explicit mention isn't swallowed by a less-specific type)
        mentioned_usernames = data.get("mentioned_usernames") or []
        for username in mentioned_usernames:
            result_mention = await db.execute(
                select(UserSearch.user_id).where(UserSearch.username == username)
            )
            mentioned_user_id = result_mention.scalar_one_or_none()
            if mentioned_user_id and mentioned_user_id not in notified_ids:
                db.add(Notification(
                    recipient_id=mentioned_user_id,
                    actor_id=author_id,
                    notification_type=NotificationType.MENTION_IN_COMMENT.value,
                    target_id=comment_id,
                    target_type="comment",
                    post_id=post_id,
                    created_at=datetime.utcnow(),
                ))
                created_notifications.append((mentioned_user_id, NotificationType.MENTION_IN_COMMENT.value))
                notified_ids.add(mentioned_user_id)

        # Notify post author
        if post_author_id not in notified_ids:
            db.add(Notification(
                recipient_id=post_author_id,
                actor_id=author_id,
                notification_type=NotificationType.COMMENT_ON_POST.value,
                target_id=comment_id,
                target_type="comment",
                post_id=post_id,
                created_at=datetime.utcnow(),
            ))
            created_notifications.append((post_author_id, NotificationType.COMMENT_ON_POST.value))
            notified_ids.add(post_author_id)

        # Notify all other commenters on this post
        all_commenters_result = await db.execute(
            select(distinct(CommentSearch.author_id)).where(
                CommentSearch.post_id == post_id
            )
        )
        all_commenter_ids = {row for row in all_commenters_result.scalars().all()}

        for commenter_id in all_commenter_ids:
            if commenter_id in notified_ids:
                continue
            db.add(Notification(
                recipient_id=commenter_id,
                actor_id=author_id,
                notification_type=NotificationType.REPLY_TO_COMMENT.value,
                target_id=comment_id,
                target_type="comment",
                post_id=post_id,
                created_at=datetime.utcnow(),
            ))
            created_notifications.append((commenter_id, NotificationType.REPLY_TO_COMMENT.value))
            notified_ids.add(commenter_id)

        await db.commit()

    # WS: new_comment broadcast
    room = f"post:{post_id}"
    room_clients = len(manager._rooms.get(room, set()))
    logger.info(f"[comment.created] ▶ broadcasting new_comment to room={room}, clients={room_clients}")
    await manager.broadcast(room, {
        "type": "new_comment",
        "comment_id": str(comment_id),
        "post_id": str(post_id),
        "author_id": str(author_id),
        "author_username": author_username,
        "body": data["body"][:200],
    })

    # WS: notification push per recipient
    for recipient_id, notif_type in created_notifications:
        await manager.broadcast(f"user:{recipient_id}", {
            "type": "notification",
            "notification_type": notif_type,
            "actor_id": str(author_id),
            "author_username": author_username,
            "target_id": str(comment_id),
            "target_type": "comment",
            "post_id": str(post_id),
        })

    await mark_processed(event_id)
    logger.info(f"[comment.created] processed comment {data['comment_id']}")


async def start_comment_created_consumer() -> None:
    await _run_consumer("comment.created", _handle_comment_created, "comment.created")
