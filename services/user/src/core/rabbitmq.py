import asyncio
import json
import logging
from uuid import UUID

import aio_pika

from .config import settings
from ..database import SessionLocal
from ..services.user import UserProfileService

logger = logging.getLogger(__name__)


async def _process_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process():
        try:
            data = json.loads(message.body)
            async with SessionLocal() as db:
                service = UserProfileService(db)
                await service.create_profile(
                    user_id=UUID(data["user_id"]),
                    username=data["username"],
                    name=data["name"],
                )
            logger.info(f"Created profile for user {data['username']}")
        except Exception as e:
            logger.error(f"Failed to process user.registered: {e}")


async def start_user_registered_consumer() -> None:
    while True:
        try:
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=1)
                queue = await channel.declare_queue("user.registered", durable=True)
                logger.info("RabbitMQ consumer started — listening on user.registered")
                async with queue.iterator() as queue_iter:
                    async for message in queue_iter:
                        await _process_message(message)
        except Exception as e:
            logger.error(f"RabbitMQ consumer error, retrying in 5s: {e}")
            await asyncio.sleep(5)
