import json
import logging
import uuid as _uuid

import aio_pika

from .config import settings

logger = logging.getLogger(__name__)


async def publish_user_created(
    user_id: str,
    username: str,
    name: str,
    email: str,
    avatar_url: str | None,
    about: str | None,
    karma: int,
    role: str,
    created_at: str,
) -> None:
    event_id = str(_uuid.uuid4())
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        async with connection:
            channel = await connection.channel()
            await channel.declare_queue("user.created", durable=True)
            message = aio_pika.Message(
                body=json.dumps({
                    "event_id": event_id,
                    "user_id": user_id,
                    "username": username,
                    "name": name,
                    "email": email,
                    "avatar_url": avatar_url,
                    "about": about,
                    "karma": karma,
                    "role": role,
                    "created_at": created_at,
                }).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await channel.default_exchange.publish(message, routing_key="user.created")
            logger.info(f"Published user.created for {username}")
    except Exception as e:
        logger.error(f"Failed to publish user.created: {e}")
