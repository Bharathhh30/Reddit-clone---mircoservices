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


async def publish_post_created(
    post_id: str,
    title: str,
    body: str | None,
    post_type: str,
    author_id: str,
    community_id: str,
    created_at: str,
) -> None:
    payload = {
        "event_id": str(_uuid.uuid4()),
        "post_id": post_id,
        "title": title,
        "body": body,
        "post_type": post_type,
        "author_id": author_id,
        "community_id": community_id,
        "created_at": created_at,
    }
    # community service consumer
    await _publish("post.created", payload)


async def publish_post_updated(
    post_id: str,
    title: str,
    body: str | None,
    updated_at: str,
) -> None:
    await _publish("post.updated", {
        "event_id": str(_uuid.uuid4()),
        "post_id": post_id,
        "title": title,
        "body": body,
        "updated_at": updated_at,
    })


async def publish_comment_created(
    comment_id: str,
    body: str,
    post_id: str,
    post_title: str,
    author_id: str,
    post_author_id: str,
    parent_id: str | None,
    parent_author_id: str | None,
    community_id: str,
    created_at: str,
) -> None:
    await _publish("comment.created", {
        "event_id": str(_uuid.uuid4()),
        "comment_id": comment_id,
        "body": body,
        "post_id": post_id,
        "post_title": post_title,
        "author_id": author_id,
        "post_author_id": post_author_id,
        "parent_id": parent_id,
        "parent_author_id": parent_author_id,
        "community_id": community_id,
        "created_at": created_at,
    })


async def publish_vote_cast(
    action: str,
    target_id: str,
    target_type: str,
    voter_id: str,
    target_author_id: str,
    value: int,
) -> None:
    await _publish("vote.cast", {
        "event_id": str(_uuid.uuid4()),
        "action": action,
        "target_id": target_id,
        "target_type": target_type,
        "voter_id": voter_id,
        "target_author_id": target_author_id,
        "value": value,
    })
