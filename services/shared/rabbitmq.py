import json
import logging
import asyncio
from typing import Any, Callable, Awaitable

import aio_pika
from aio_pika import ExchangeType, IncomingMessage

from .events import EXCHANGE_NAME

logger = logging.getLogger(__name__)

# Type alias — a handler is any async function that takes a dict
Handler = Callable[[dict[str, Any]], Awaitable[None]]


class RabbitMQPublisher:
    """Use this in services that SEND events (Auth, Content, Community)."""

    def __init__(self):
        self._connection = None
        self._channel = None
        self._exchange = None

    async def connect(self, url: str):
        self._connection = await aio_pika.connect_robust(url)
        self._channel = await self._connection.channel()
        self._exchange = await self._channel.declare_exchange(
            EXCHANGE_NAME, ExchangeType.TOPIC, durable=True
        )
        logger.info("Publisher connected to RabbitMQ")

    async def publish(self, routing_key: str, payload: dict[str, Any]):
        body = json.dumps(payload).encode()
        message = aio_pika.Message(
            body=body,
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,  # survive broker restart
            content_type="application/json",
        )
        await self._exchange.publish(message, routing_key=routing_key)
        logger.info(f"Published [{routing_key}]: {payload}")

    async def close(self):
        if self._connection:
            await self._connection.close()


class RabbitMQConsumer:
    """Use this in services that RECEIVE events (User, Community, Platform)."""

    def __init__(self):
        self._connection = None
        self._channel = None
        self._exchange = None
        self._queue = None
        self._handlers: dict[str, Handler] = {}

    async def connect(self, url: str, queue_name: str):
        self._connection = await aio_pika.connect_robust(url)
        self._channel = await self._connection.channel()
        await self._channel.set_qos(prefetch_count=10)
        self._exchange = await self._channel.declare_exchange(
            EXCHANGE_NAME, ExchangeType.TOPIC, durable=True
        )
        # durable=True → queue survives RabbitMQ restart
        self._queue = await self._channel.declare_queue(queue_name, durable=True)
        logger.info(f"Consumer connected — queue: {queue_name}")

    async def subscribe(self, routing_keys: list[str], handler: Handler):
        """Bind routing keys to this queue and register the handler."""
        for key in routing_keys:
            await self._queue.bind(self._exchange, routing_key=key)
            self._handlers[key] = handler
            logger.info(f"Subscribed to: {key}")

    async def start_consuming(self):
        """Start listening. Runs forever — call this in asyncio.create_task()."""

        async def _on_message(message: IncomingMessage):
            async with message.process(requeue=True):  # requeue on failure
                try:
                    payload = json.loads(message.body.decode())
                    handler = self._handlers.get(message.routing_key)
                    if handler:
                        await handler(payload)
                    else:
                        logger.warning(f"No handler for: {message.routing_key}")
                except Exception as e:
                    logger.exception(f"Error handling [{message.routing_key}]: {e}")

        await self._queue.consume(_on_message)
        logger.info("Consumer is now listening...")
        await asyncio.Future()  # block forever

    async def close(self):
        if self._connection:
            await self._connection.close()