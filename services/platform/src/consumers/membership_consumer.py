import logging
from datetime import datetime
from uuid import UUID

from ..database import SessionLocal
from ..models.notification import Notification
from ..core.redis import is_processed, mark_processed
from ..core.enums import NotificationType
from ..core.connection_manager import manager
from .base import _run_consumer

logger = logging.getLogger(__name__)


async def _handle_join_requested(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        return

    community_id = UUID(data["community_id"])
    community_name = data["community_name"]
    user_id = UUID(data["user_id"])
    username = data.get("username", "Someone")
    creator_id = UUID(data["creator_id"])

    async with SessionLocal() as db:
        db.add(Notification(
            recipient_id=creator_id,
            actor_id=user_id,
            notification_type=NotificationType.JOIN_REQUEST_RECEIVED.value,
            target_id=community_id,
            target_type="community",
            extra_data={"community_name": community_name, "username": username},
            created_at=datetime.utcnow(),
        ))
        await db.commit()

    await manager.broadcast(f"user:{creator_id}", {
        "type": "notification",
        "notification_type": NotificationType.JOIN_REQUEST_RECEIVED.value,
        "community_name": community_name,
        "author_username": username,
    })

    await mark_processed(event_id)
    logger.info(f"[community.join_requested] user {user_id} requested to join {community_id}")


async def _handle_join_approved(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        return

    community_id = UUID(data["community_id"])
    community_name = data["community_name"]
    user_id = UUID(data["user_id"])

    async with SessionLocal() as db:
        db.add(Notification(
            recipient_id=user_id,
            actor_id=user_id,  # system notification
            notification_type=NotificationType.JOIN_REQUEST_APPROVED.value,
            target_id=community_id,
            target_type="community",
            extra_data={"community_name": community_name},
            created_at=datetime.utcnow(),
        ))
        await db.commit()

    await manager.broadcast(f"user:{user_id}", {
        "type": "notification",
        "notification_type": NotificationType.JOIN_REQUEST_APPROVED.value,
        "community_name": community_name,
    })

    await mark_processed(event_id)
    logger.info(f"[community.join_approved] user {user_id} approved for {community_id}")


async def _handle_role_updated(data: dict) -> None:
    event_id = data["event_id"]
    if await is_processed(event_id):
        return

    community_id = UUID(data["community_id"])
    community_name = data["community_name"]
    user_id = UUID(data["user_id"])
    old_role = data["old_role"]
    new_role = data["new_role"]
    actor_id = data.get("actor_id", "")
    actor_username = data.get("actor_username", "")

    async with SessionLocal() as db:
        db.add(Notification(
            recipient_id=user_id,
            actor_id=UUID(actor_id) if actor_id else user_id,
            notification_type=NotificationType.ROLE_UPDATED.value,
            target_id=community_id,
            target_type="community",
            extra_data={
                "community_name": community_name,
                "old_role": old_role,
                "new_role": new_role,
                "actor_username": actor_username,
            },
            created_at=datetime.utcnow(),
        ))
        await db.commit()

    await manager.broadcast(f"user:{user_id}", {
        "type": "notification",
        "notification_type": NotificationType.ROLE_UPDATED.value,
        "community_name": community_name,
        "old_role": old_role,
        "new_role": new_role,
    })

    await mark_processed(event_id)
    logger.info(f"[community.role_updated] user {user_id} role changed from {old_role} to {new_role} in {community_id}")


async def start_join_requested_consumer() -> None:
    await _run_consumer("community.join_requested", _handle_join_requested, "community.join_requested")


async def start_join_approved_consumer() -> None:
    await _run_consumer("community.join_approved", _handle_join_approved, "community.join_approved")


async def start_role_updated_consumer() -> None:
    await _run_consumer("community.role_updated", _handle_role_updated, "community.role_updated")
