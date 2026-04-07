import json
import logging
import uuid as _uuid

import aio_pika

from .config import settings

logger = logging.getLogger(__name__)


async def _publish(queue: str, payload: dict) -> None:
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            await channel.declare_queue(queue, durable=True)
            message = aio_pika.Message(
                body=json.dumps(payload).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await channel.default_exchange.publish(message, routing_key=queue)
            logger.info(f"Published {queue} event_id={payload.get('event_id')}")
    except Exception as e:
        logger.error(f"Failed to publish {queue}: {e}")


async def publish_community_created(
    community_id: str,
    name: str,
    slug: str,
    description: str | None,
    community_type: str,
    creator_id: str,
    created_at: str,
) -> None:
    await _publish("community.created", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "name": name,
        "slug": slug,
        "description": description,
        "type": community_type,
        "creator_id": creator_id,
        "created_at": created_at,
    })


async def publish_community_updated(
    community_id: str,
    name: str,
    slug: str,
    description: str | None,
    updated_at: str,
) -> None:
    await _publish("community.updated", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "name": name,
        "slug": slug,
        "description": description,
        "updated_at": updated_at,
    })


async def publish_member_banned(
    community_id: str,
    user_id: str,
    banned_by: str,
    reason: str | None,
    banned_until: str,
    community_name: str = "",
) -> None:
    await _publish("community.member_banned", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "community_name": community_name,
        "user_id": user_id,
        "banned_by": banned_by,
        "reason": reason,
        "banned_until": banned_until,
    })


async def publish_member_unbanned(
    community_id: str,
    user_id: str,
    community_name: str = "",
    unbanned_by: str = "",
) -> None:
    await _publish("community.member_unbanned", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "community_name": community_name,
        "user_id": user_id,
        "unbanned_by": unbanned_by,
    })


async def publish_member_joined(community_id: str, user_id: str) -> None:
    await _publish("community.member_joined", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "user_id": user_id,
    })


async def publish_member_left(community_id: str, user_id: str) -> None:
    await _publish("community.member_left", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "user_id": user_id,
    })


async def publish_member_removed(
    community_id: str,
    community_name: str,
    user_id: str,
    removed_by: str,
    reason: str,
) -> None:
    await _publish("community.member_removed", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "community_name": community_name,
        "user_id": user_id,
        "removed_by": removed_by,
        "reason": reason,
    })


async def publish_join_requested(community_id: str, community_name: str, user_id: str, username: str, creator_id: str) -> None:
    await _publish("community.join_requested", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "community_name": community_name,
        "user_id": user_id,
        "username": username,
        "creator_id": creator_id,
    })


async def publish_join_approved(community_id: str, community_name: str, user_id: str) -> None:
    await _publish("community.join_approved", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "community_name": community_name,
        "user_id": user_id,
    })


async def publish_role_updated(community_id: str, community_name: str, user_id: str, old_role: str, new_role: str, actor_id: str = "", actor_username: str = "") -> None:
    await _publish("community.role_updated", {
        "event_id": str(_uuid.uuid4()),
        "community_id": community_id,
        "community_name": community_name,
        "user_id": user_id,
        "old_role": old_role,
        "new_role": new_role,
        "actor_id": actor_id,
        "actor_username": actor_username,
    })
