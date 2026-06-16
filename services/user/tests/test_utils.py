"""Tests for User service utilities and dependencies."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.dependencies import get_current_user


# ── redis ───────────────────────────────────────────────────────


class TestRedisCache:
    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_get_cached_hit(self, mock_get_redis):
        from src.core.redis import get_cached
        import json
        mock_redis = AsyncMock()
        mock_redis.get.return_value = json.dumps({"username": "john"})
        mock_get_redis.return_value = mock_redis

        result = await get_cached("user:profile:123")
        assert result == {"username": "john"}

    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_get_cached_miss(self, mock_get_redis):
        from src.core.redis import get_cached
        mock_redis = AsyncMock()
        mock_redis.get.return_value = None
        mock_get_redis.return_value = mock_redis

        result = await get_cached("user:profile:123")
        assert result is None

    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_set_cached(self, mock_get_redis):
        from src.core.redis import set_cached
        mock_redis = AsyncMock()
        mock_get_redis.return_value = mock_redis

        await set_cached("key", {"data": "val"}, ttl=300)
        mock_redis.set.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_invalidate(self, mock_get_redis):
        from src.core.redis import invalidate
        mock_redis = AsyncMock()
        mock_redis.delete.return_value = 1
        mock_get_redis.return_value = mock_redis

        await invalidate("key")
        mock_redis.delete.assert_awaited_once_with("key")

    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_invalidate_not_found(self, mock_get_redis):
        from src.core.redis import invalidate
        mock_redis = AsyncMock()
        mock_redis.delete.return_value = 0
        mock_get_redis.return_value = mock_redis

        await invalidate("missing-key")
        mock_redis.delete.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.redis._redis_client", None)
    @patch("src.core.redis.aioredis")
    async def test_get_redis_singleton(self, mock_aioredis):
        import src.core.redis as redis_mod
        redis_mod._redis_client = None
        mock_client = MagicMock()
        mock_aioredis.from_url.return_value = mock_client

        from src.core.redis import get_redis
        result = get_redis()
        assert result == mock_client
        mock_aioredis.from_url.assert_called_once()

        # Second call should return cached client
        result2 = get_redis()
        assert mock_aioredis.from_url.call_count == 1
        redis_mod._redis_client = None  # cleanup


# ── dependencies ────────────────────────────────────────────────


class TestGetCurrentUser:
    @pytest.mark.asyncio
    async def test_valid_user_id(self):
        uid = uuid.uuid4()
        request = MagicMock()
        request.headers.get.return_value = str(uid)

        result = await get_current_user(request)
        assert result == uid

    @pytest.mark.asyncio
    async def test_missing_header(self):
        request = MagicMock()
        request.headers.get.return_value = None

        with pytest.raises(Exception, match="Not authenticated"):
            await get_current_user(request)

    @pytest.mark.asyncio
    async def test_invalid_uuid(self):
        request = MagicMock()
        request.headers.get.return_value = "not-a-uuid"

        with pytest.raises(Exception, match="Invalid user identity"):
            await get_current_user(request)


# ── rabbitmq ────────────────────────────────────────────────────


class TestRabbitMQ:
    @pytest.mark.asyncio
    @patch("src.core.rabbitmq.aio_pika")
    async def test_publish_user_updated(self, mock_pika):
        from src.core.rabbitmq import publish_user_updated

        mock_conn = AsyncMock()
        mock_channel = AsyncMock()
        mock_exchange = AsyncMock()
        mock_pika.connect_robust = AsyncMock(return_value=mock_conn)
        mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_conn.__aexit__ = AsyncMock(return_value=False)
        mock_conn.channel.return_value = mock_channel
        mock_channel.declare_exchange.return_value = mock_exchange
        mock_pika.Message = MagicMock()
        mock_pika.DeliveryMode.PERSISTENT = 2
        mock_pika.ExchangeType.FANOUT = "fanout"

        await publish_user_updated(
            user_id="uid-123", username="john",
            name="John", avatar_url=None, about=None,
        )

        mock_channel.declare_exchange.assert_awaited_once()
        mock_exchange.publish.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq.aio_pika")
    async def test_publish_direct_queue(self, mock_pika):
        from src.core.rabbitmq import _publish

        mock_conn = AsyncMock()
        mock_channel = AsyncMock()
        mock_pika.connect_robust = AsyncMock(return_value=mock_conn)
        mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_conn.__aexit__ = AsyncMock(return_value=False)
        mock_conn.channel.return_value = mock_channel
        mock_pika.Message = MagicMock()
        mock_pika.DeliveryMode.PERSISTENT = 2

        await _publish("some.direct.queue", {"key": "value"})

        mock_channel.declare_queue.assert_awaited_once()
        mock_channel.default_exchange.publish.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq.SessionLocal")
    async def test_process_message(self, mock_session_local):
        from src.core.rabbitmq import _process_message
        import json

        mock_db = AsyncMock()
        mock_session_local.return_value.__aenter__ = AsyncMock(return_value=mock_db)
        mock_session_local.return_value.__aexit__ = AsyncMock(return_value=False)

        mock_message = AsyncMock()
        mock_message.body = json.dumps({
            "user_id": str(uuid.uuid4()),
            "username": "john",
            "name": "John",
        }).encode()
        mock_message.process = MagicMock(return_value=AsyncMock())
        mock_message.process.return_value.__aenter__ = AsyncMock()
        mock_message.process.return_value.__aexit__ = AsyncMock(return_value=False)

        with patch("src.core.rabbitmq.UserProfileService", create=True) as mock_svc_cls:
            mock_svc = AsyncMock()
            mock_svc_cls.return_value = mock_svc
            # Need to patch the lazy import inside the function
            with patch("src.services.user.UserProfileService") as mock_svc_cls2:
                mock_svc_cls2.return_value = mock_svc
                await _process_message(mock_message)
