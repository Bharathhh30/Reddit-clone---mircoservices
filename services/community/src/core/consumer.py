import asyncio
import json
import logging
import uuid

import aio_pika

from .config import settings
from ..database import SessionLocal
from ..repositories.community import CommunityRepository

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
    try:
        connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)
        queue = await channel.declare_queue("post.created", durable=True)
        await queue.consume(_handle_post_created)
        logger.info("Community service consuming post.created queue")
        # Keep consuming indefinitely
        await asyncio.Future()
    except Exception as e:
        logger.error(f"post.created consumer failed: {e}")
