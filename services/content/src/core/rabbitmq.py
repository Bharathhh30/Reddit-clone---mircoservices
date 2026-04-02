import json
import logging

import aio_pika

from .config import settings

logger = logging.getLogger(__name__)


async def publish_post_created(post_id: str, community_id: str, author_id: str, title: str) -> None:
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            await channel.declare_queue("post.created", durable=True)
            message = aio_pika.Message(
                body=json.dumps({
                    "post_id": post_id,
                    "community_id": community_id,
                    "author_id": author_id,
                    "title": title,
                }).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await channel.default_exchange.publish(message, routing_key="post.created")
            logger.info(f"Published post.created for post {post_id}")
    except Exception as e:
        logger.error(f"Failed to publish post.created: {e}")
