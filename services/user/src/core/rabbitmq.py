import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from uuid import UUID

import aio_pika

from .config import settings
from ..database import SessionLocal

logger = logging.getLogger(__name__)


async def _publish(queue: str, payload: dict) -> None:
    connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    async with connection:
        channel = await connection.channel()
        message = aio_pika.Message(
            body=json.dumps(payload).encode(),
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        # Use fanout exchange for events consumed by multiple services
        if queue == "user.updated":
            exchange = await channel.declare_exchange(queue, aio_pika.ExchangeType.FANOUT, durable=True)
            await exchange.publish(message, routing_key="")
        else:
            await channel.declare_queue(queue, durable=True)
            await channel.default_exchange.publish(message, routing_key=queue)
        logger.info(f"Published to {queue}: {payload}")


async def publish_user_updated(
    user_id: str,
    username: str,
    name: str | None,
    avatar_url: str | None,
    about: str | None,
) -> None:
    await _publish(
        "user.updated",
        {
            "event_id": str(uuid.uuid4()),
            "user_id": user_id,
            "username": username,
            "name": name,
            "avatar_url": avatar_url,
            "about": about,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
    )


async def _process_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process():
        try:
            data = json.loads(message.body)
            async with SessionLocal() as db:
                from ..services.user import UserProfileService  # lazy — avoids circular import
                service = UserProfileService(db)
                await service.create_profile(
                    user_id=UUID(data["user_id"]),
                    username=data["username"],
                    name=data["name"],
                )
            logger.info(f"Created profile for user {data['username']}")
        except Exception as e:
            logger.error(f"Failed to process user.created: {e}")


async def start_user_registered_consumer() -> None:
    while True:
        try:
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=1)
                exchange = await channel.declare_exchange("user.created", aio_pika.ExchangeType.FANOUT, durable=True)
                queue = await channel.declare_queue("user.created.user", durable=True)
                await queue.bind(exchange)
                logger.info("RabbitMQ consumer started — listening on user.created via fanout")
                async with queue.iterator() as queue_iter:
                    async for message in queue_iter:
                        await _process_message(message)
        except Exception as e:
            logger.error(f"RabbitMQ consumer error, retrying in 5s: {e}")
            await asyncio.sleep(5)
