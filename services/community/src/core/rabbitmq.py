import json
import logging

import aio_pika

from .config import settings

logger = logging.getLogger(__name__)


async def publish_community_created(community_id: str, slug: str, creator_id: str) -> None:
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            await channel.declare_queue("community.created", durable=True)
            message = aio_pika.Message(
                body=json.dumps({
                    "community_id": community_id,
                    "slug": slug,
                    "creator_id": creator_id,
                }).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await channel.default_exchange.publish(message, routing_key="community.created")
            logger.info(f"Published community.created for {slug}")
    except Exception as e:
        logger.error(f"Failed to publish community.created: {e}")
