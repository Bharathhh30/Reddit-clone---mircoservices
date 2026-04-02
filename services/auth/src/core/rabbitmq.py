import json
import logging

import aio_pika

from .config import settings

logger = logging.getLogger(__name__)


async def publish_user_registered(user_id: str, username: str, name: str) -> None:
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            await channel.declare_queue("user.registered", durable=True)
            message = aio_pika.Message(
                body=json.dumps({"user_id": user_id, "username": username, "name": name}).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await channel.default_exchange.publish(message, routing_key="user.registered")
            logger.info(f"Published user.registered for {username}")
    except Exception as e:
        logger.error(f"Failed to publish user.registered: {e}")
