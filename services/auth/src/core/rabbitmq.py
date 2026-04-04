import asyncio
import json
import logging
import uuid as _uuid

import aio_pika

from .config import settings

logger = logging.getLogger(__name__)


async def _handle_user_updated(message: aio_pika.IncomingMessage) -> None:
    async with message.process():
        try:
            data = json.loads(message.body)
            user_id = _uuid.UUID(data["user_id"])
            from ..database import SessionLocal
            from sqlalchemy import select
            from ..models.user import User
            async with SessionLocal() as db:
                result = await db.execute(select(User).where(User.id == user_id))
                user = result.scalar_one_or_none()
                if user:
                    if "avatar_url" in data:
                        user.avatar_url = data["avatar_url"]
                    if "name" in data and data["name"] is not None:
                        user.name = data["name"]
                    if "about" in data:
                        user.about = data["about"]
                    await db.commit()
                    logger.info(f"Auth: synced user profile for {user_id}")
                else:
                    logger.warning(f"Auth: user {user_id} not found for update sync")
        except Exception as e:
            logger.error(f"Auth: failed to handle user.updated: {e}")


async def start_user_updated_consumer() -> None:
    while True:
        try:
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=10)
                queue = await channel.declare_queue("user.updated.auth", durable=True)
                exchange = await channel.declare_exchange("user.updated", aio_pika.ExchangeType.FANOUT, durable=True)
                await queue.bind(exchange)
                await queue.consume(_handle_user_updated)
                logger.info("Auth service consuming user.updated via fanout")
                await asyncio.Future()
        except Exception as e:
            logger.error(f"Auth: user.updated consumer failed: {e}")
            await asyncio.sleep(5)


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
            exchange = await channel.declare_exchange("user.created", aio_pika.ExchangeType.FANOUT, durable=True)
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
            await exchange.publish(message, routing_key="")
            logger.info(f"Published user.created for {username}")
    except Exception as e:
        logger.error(f"Failed to publish user.created: {e}")
