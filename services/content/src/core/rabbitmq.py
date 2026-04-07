import json
import logging
import uuid as _uuid

import aio_pika

from .config import settings

logger = logging.getLogger(__name__)


# Queues consumed by multiple services need fanout exchanges
_FANOUT_EVENTS = {"post.created", "user.created"}


async def _process_user_updated(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process():
        try:
            data = json.loads(message.body)
            from ..database import SessionLocal
            from ..repositories.post import PostRepository
            from ..repositories.comment import CommentRepository
            async with SessionLocal() as db:
                post_repo = PostRepository(db)
                comment_repo = CommentRepository(db)
                user_id = _uuid.UUID(data["user_id"])
                avatar_url = data.get("avatar_url")
                username = data.get("username")
                await post_repo.update_author_avatar(
                    author_id=user_id,
                    avatar_url=avatar_url,
                    username=username,
                )
                await comment_repo.update_author_info(
                    author_id=user_id,
                    avatar_url=avatar_url,
                    username=username,
                )
                await db.commit()
            logger.info(f"Updated author info on posts+comments for user {data['user_id']}")
        except Exception as e:
            logger.error(f"Failed to process user.updated: {e}")


async def start_user_updated_consumer() -> None:
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        channel = await connection.channel()
        queue = await channel.declare_queue("user.updated.content", durable=True)
        exchange = await channel.declare_exchange("user.updated", aio_pika.ExchangeType.FANOUT, durable=True)
        await queue.bind(exchange)
        await queue.consume(_process_user_updated)
        logger.info("Content service consuming user.updated events via fanout")
    except Exception as e:
        logger.error(f"Failed to start user.updated consumer: {e}")


async def _publish(queue: str, payload: dict) -> None:
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            message = aio_pika.Message(
                body=json.dumps(payload).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            if queue in _FANOUT_EVENTS:
                exchange = await channel.declare_exchange(queue, aio_pika.ExchangeType.FANOUT, durable=True)
                await exchange.publish(message, routing_key="")
            else:
                await channel.declare_queue(queue, durable=True)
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
    mentioned_usernames: list[str] | None = None,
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
        "mentioned_usernames": mentioned_usernames or [],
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
