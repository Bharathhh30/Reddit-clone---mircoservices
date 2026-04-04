import asyncio
import json
import logging
import uuid

import aio_pika

from .config import settings
from ..database import SessionLocal
from ..repositories.community import CommunityRepository
from ..repositories.community_member import CommunityMemberRepository

logger = logging.getLogger(__name__)


async def _handle_post_created(message: aio_pika.IncomingMessage) -> None:
    async with message.process():
        try:
            data = json.loads(message.body)
            community_id = uuid.UUID(data["community_id"])
            async with SessionLocal() as db:
                repo = CommunityRepository(db)
                community = await repo.get_by_id(community_id)
                if community:
                    community.post_count += 1
                    await db.commit()
                    logger.info(
                        f"Incremented post_count for community {community_id}"
                    )
                else:
                    logger.warning(
                        f"post.created: community {community_id} not found"
                    )
        except Exception as e:
            logger.error(f"Error handling post.created: {e}")


async def start_post_created_consumer() -> None:
    while True:
        try:
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=10)
                exchange = await channel.declare_exchange("post.created", aio_pika.ExchangeType.FANOUT, durable=True)
                queue = await channel.declare_queue("post.created.community", durable=True)
                await queue.bind(exchange)
                await queue.consume(_handle_post_created)
                logger.info("Community service consuming post.created via fanout")
                await asyncio.Future()
        except Exception as e:
            logger.error(f"post.created consumer failed: {e}")
            await asyncio.sleep(5)


async def _handle_user_updated(message: aio_pika.IncomingMessage) -> None:
    async with message.process():
        try:
            data = json.loads(message.body)
            user_id = uuid.UUID(data["user_id"])
            avatar_url = data.get("avatar_url")
            async with SessionLocal() as db:
                repo = CommunityMemberRepository(db)
                await repo.update_avatar(user_id, avatar_url)
                logger.info(f"Updated avatar for user {user_id} across community memberships")
        except Exception as e:
            logger.error(f"Error handling user.updated in community: {e}")


async def start_user_updated_consumer() -> None:
    while True:
        try:
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=10)
                queue = await channel.declare_queue("user.updated.community", durable=True)
                exchange = await channel.declare_exchange("user.updated", aio_pika.ExchangeType.FANOUT, durable=True)
                await queue.bind(exchange)
                await queue.consume(_handle_user_updated)
                logger.info("Community service consuming user.updated via fanout")
                await asyncio.Future()
        except Exception as e:
            logger.error(f"user.updated consumer failed: {e}")
            await asyncio.sleep(5)
