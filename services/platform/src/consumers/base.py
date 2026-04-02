import asyncio
import json
import logging
from datetime import datetime

import aio_pika

from ..core.config import settings

logger = logging.getLogger(__name__)


async def _run_consumer(queue_name: str, handler, label: str) -> None:
    """Generic reconnecting consumer loop."""
    while True:
        try:
            connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                await channel.set_qos(prefetch_count=1)
                queue = await channel.declare_queue(queue_name, durable=True)
                logger.info(f"Consumer started — {label} ({queue_name})")
                async with queue.iterator() as queue_iter:
                    async for message in queue_iter:
                        async with message.process(requeue=True):
                            try:
                                data = json.loads(message.body)
                                await handler(data)
                            except Exception as e:
                                logger.error(f"[{label}] handler error: {e}")
                                raise
        except Exception as e:
            logger.error(f"[{label}] connection error, retrying in 5s: {e}")
            await asyncio.sleep(5)


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)
