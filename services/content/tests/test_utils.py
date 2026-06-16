"""Tests for Content service utils, redis, community_client, rabbitmq."""
import json
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.utils import build_comment_tree


# ═══════════════════════════════════════════════════════════════
#  build_comment_tree
# ═══════════════════════════════════════════════════════════════

class TestBuildCommentTree:
    def test_empty(self):
        assert build_comment_tree([]) == []

    def test_flat_comments(self):
        c1 = {"id": "1", "parent_id": None, "content": "A"}
        c2 = {"id": "2", "parent_id": None, "content": "B"}
        result = build_comment_tree([c1, c2])
        assert len(result) == 2

    def test_nested_comments(self):
        c1 = {"id": "1", "parent_id": None, "content": "A"}
        c2 = {"id": "2", "parent_id": "1", "content": "B"}
        result = build_comment_tree([c1, c2])
        assert len(result) == 1
        assert len(result[0]["replies"]) == 1

    def test_orm_objects(self):
        c = MagicMock()
        c.id = "1"
        c.parent_id = None
        c.__dict__ = {"id": "1", "parent_id": None, "content": "A"}
        result = build_comment_tree([c])
        assert len(result) == 1


# ═══════════════════════════════════════════════════════════════
#  Redis
# ═══════════════════════════════════════════════════════════════

class TestRedis:
    @pytest.mark.asyncio
    async def test_get_cached_hit(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_r.get.return_value = json.dumps({"key": "val"})
            mock_get.return_value = mock_r
            from src.core.redis import get_cached
            result = await get_cached("test_key")
            assert result == {"key": "val"}

    @pytest.mark.asyncio
    async def test_get_cached_miss(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_r.get.return_value = None
            mock_get.return_value = mock_r
            from src.core.redis import get_cached
            result = await get_cached("test_key")
            assert result is None

    @pytest.mark.asyncio
    async def test_set_cached(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_get.return_value = mock_r
            from src.core.redis import set_cached
            await set_cached("test_key", {"a": 1})
            mock_r.set.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_invalidate_found(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_r.delete.return_value = 1
            mock_get.return_value = mock_r
            from src.core.redis import invalidate
            await invalidate("test_key")
            mock_r.delete.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_invalidate_not_found(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_r.delete.return_value = 0
            mock_get.return_value = mock_r
            from src.core.redis import invalidate
            await invalidate("test_key")

    @pytest.mark.asyncio
    async def test_invalidate_pattern(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()

            async def fake_scan_iter(match=None):
                for k in ["key1", "key2"]:
                    yield k

            mock_r.scan_iter = fake_scan_iter
            mock_r.delete = AsyncMock()
            mock_get.return_value = mock_r
            from src.core.redis import invalidate_pattern
            await invalidate_pattern("content:*")
            mock_r.delete.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_invalidate_pattern_no_keys(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()

            async def fake_scan_iter(match=None):
                return
                yield  # make it an async generator

            mock_r.scan_iter = fake_scan_iter
            mock_r.delete = AsyncMock()
            mock_get.return_value = mock_r
            from src.core.redis import invalidate_pattern
            await invalidate_pattern("content:*")
            mock_r.delete.assert_not_awaited()

    def test_get_redis_singleton(self):
        import src.core.redis as redis_mod
        old = redis_mod._redis_client
        try:
            redis_mod._redis_client = None
            with patch("src.core.redis.aioredis.from_url") as mock_from:
                mock_from.return_value = MagicMock()
                r = redis_mod.get_redis()
                assert r is not None
                mock_from.assert_called_once()
                # Second call should return cached
                r2 = redis_mod.get_redis()
                assert r2 is r
        finally:
            redis_mod._redis_client = old


# ═══════════════════════════════════════════════════════════════
#  community_client
# ═══════════════════════════════════════════════════════════════

class TestCommunityClient:
    @pytest.mark.asyncio
    async def test_check_community_ban_true(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"is_banned": True}
            client_instance = AsyncMock()
            client_instance.get.return_value = mock_resp
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import check_community_ban
            result = await check_community_ban(uuid.uuid4(), uuid.uuid4())
            assert result is True

    @pytest.mark.asyncio
    async def test_check_community_ban_error(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            client_instance = AsyncMock()
            client_instance.get.side_effect = Exception("connection error")
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import check_community_ban
            result = await check_community_ban(uuid.uuid4(), uuid.uuid4())
            assert result is False

    @pytest.mark.asyncio
    async def test_check_community_membership_found(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"user_id": "abc"}
            client_instance = AsyncMock()
            client_instance.get.return_value = mock_resp
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import check_community_membership
            result = await check_community_membership(uuid.uuid4(), uuid.uuid4())
            assert result == {"user_id": "abc"}

    @pytest.mark.asyncio
    async def test_check_community_membership_error(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            client_instance = AsyncMock()
            client_instance.get.side_effect = Exception("err")
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import check_community_membership
            result = await check_community_membership(uuid.uuid4(), uuid.uuid4())
            assert result is None

    @pytest.mark.asyncio
    async def test_get_user_community_ids_success(self):
        cid = uuid.uuid4()
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = [str(cid)]
            client_instance = AsyncMock()
            client_instance.get.return_value = mock_resp
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import get_user_community_ids
            result = await get_user_community_ids(uuid.uuid4())
            assert result == [cid]

    @pytest.mark.asyncio
    async def test_get_user_community_ids_error(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            client_instance = AsyncMock()
            client_instance.get.side_effect = Exception("err")
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import get_user_community_ids
            result = await get_user_community_ids(uuid.uuid4())
            assert result == []

    @pytest.mark.asyncio
    async def test_get_private_community_ids_success(self):
        cid = uuid.uuid4()
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = [str(cid)]
            client_instance = AsyncMock()
            client_instance.get.return_value = mock_resp
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import get_private_community_ids
            result = await get_private_community_ids()
            assert result == [cid]

    @pytest.mark.asyncio
    async def test_get_private_community_ids_error(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            client_instance = AsyncMock()
            client_instance.get.side_effect = Exception("err")
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import get_private_community_ids
            result = await get_private_community_ids()
            assert result == []

    @pytest.mark.asyncio
    async def test_get_community_type_success(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = {"community_type": "private"}
            client_instance = AsyncMock()
            client_instance.get.return_value = mock_resp
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import get_community_type
            result = await get_community_type(uuid.uuid4())
            assert result == "private"

    @pytest.mark.asyncio
    async def test_get_community_type_error(self):
        with patch("src.core.community_client.httpx.AsyncClient") as MockClient:
            client_instance = AsyncMock()
            client_instance.get.side_effect = Exception("err")
            client_instance.__aenter__ = AsyncMock(return_value=client_instance)
            client_instance.__aexit__ = AsyncMock(return_value=False)
            MockClient.return_value = client_instance

            from src.core.community_client import get_community_type
            result = await get_community_type(uuid.uuid4())
            assert result is None


# ═══════════════════════════════════════════════════════════════
#  RabbitMQ
# ═══════════════════════════════════════════════════════════════

class TestRabbitMQ:
    @pytest.mark.asyncio
    @patch("src.core.rabbitmq.aio_pika.connect_robust", new_callable=AsyncMock)
    async def test_publish_fanout(self, mock_connect):
        conn = AsyncMock()
        channel = AsyncMock()
        exchange = AsyncMock()
        conn.channel.return_value = channel
        channel.declare_exchange.return_value = exchange
        mock_connect.return_value = conn
        conn.__aenter__ = AsyncMock(return_value=conn)
        conn.__aexit__ = AsyncMock(return_value=False)

        from src.core.rabbitmq import _publish
        await _publish("post.created", {"event_id": "123"})
        exchange.publish.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq.aio_pika.connect_robust", new_callable=AsyncMock)
    async def test_publish_direct(self, mock_connect):
        conn = AsyncMock()
        channel = AsyncMock()
        conn.channel.return_value = channel
        mock_connect.return_value = conn
        conn.__aenter__ = AsyncMock(return_value=conn)
        conn.__aexit__ = AsyncMock(return_value=False)

        from src.core.rabbitmq import _publish
        await _publish("comment.created", {"event_id": "456"})
        channel.default_exchange.publish.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq.aio_pika.connect_robust", new_callable=AsyncMock)
    async def test_publish_error(self, mock_connect):
        mock_connect.side_effect = Exception("connection failed")
        from src.core.rabbitmq import _publish
        # Should not raise
        await _publish("test.queue", {"event_id": "789"})

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq._publish", new_callable=AsyncMock)
    async def test_publish_post_created(self, mock_pub):
        from src.core.rabbitmq import publish_post_created
        await publish_post_created(
            post_id="1", title="T", body="B", post_type="text",
            author_id="2", community_id="3", created_at="2025-01-01",
        )
        mock_pub.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq._publish", new_callable=AsyncMock)
    async def test_publish_post_updated(self, mock_pub):
        from src.core.rabbitmq import publish_post_updated
        await publish_post_updated(post_id="1", title="T", body="B", updated_at="2025-01-01")
        mock_pub.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq._publish", new_callable=AsyncMock)
    async def test_publish_comment_created(self, mock_pub):
        from src.core.rabbitmq import publish_comment_created
        await publish_comment_created(
            comment_id="1", body="B", post_id="2", post_title="T",
            author_id="3", post_author_id="4", parent_id=None,
            parent_author_id=None, community_id="5", created_at="2025-01-01",
        )
        mock_pub.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.core.rabbitmq._publish", new_callable=AsyncMock)
    async def test_publish_vote_cast(self, mock_pub):
        from src.core.rabbitmq import publish_vote_cast
        await publish_vote_cast(
            action="created", target_id="1", target_type="post",
            voter_id="2", target_author_id="3", value=1,
        )
        mock_pub.assert_awaited_once()


# ═══════════════════════════════════════════════════════════════
#  Dependencies
# ═══════════════════════════════════════════════════════════════

class _FakeHeaders(dict):
    def get(self, key, default=""):
        return super().get(key, default)


class TestDependencies:
    @pytest.mark.asyncio
    async def test_get_current_user_valid(self):
        uid = uuid.uuid4()
        request = MagicMock()
        request.headers = _FakeHeaders({"x-user-id": str(uid), "x-username": "test", "x-avatar-url": ""})
        from src.core.dependencies import get_current_user
        result = await get_current_user(request)
        assert result.id == uid

    @pytest.mark.asyncio
    async def test_get_current_user_missing(self):
        request = MagicMock()
        request.headers = _FakeHeaders({})
        from src.core.dependencies import get_current_user
        with pytest.raises(Exception, match="Not authenticated"):
            await get_current_user(request)

    @pytest.mark.asyncio
    async def test_get_current_user_invalid_uuid(self):
        request = MagicMock()
        request.headers = _FakeHeaders({"x-user-id": "not-a-uuid"})
        from src.core.dependencies import get_current_user
        with pytest.raises(Exception, match="Invalid user identity"):
            await get_current_user(request)

    @pytest.mark.asyncio
    async def test_get_optional_user_present(self):
        uid = uuid.uuid4()
        request = MagicMock()
        request.headers = _FakeHeaders({"x-user-id": str(uid), "x-username": "u", "x-avatar-url": ""})
        from src.core.dependencies import get_optional_current_user
        result = await get_optional_current_user(request)
        assert result is not None
        assert result.id == uid

    @pytest.mark.asyncio
    async def test_get_optional_user_absent(self):
        request = MagicMock()
        request.headers = _FakeHeaders({})
        from src.core.dependencies import get_optional_current_user
        result = await get_optional_current_user(request)
        assert result is None

    @pytest.mark.asyncio
    async def test_get_optional_user_invalid(self):
        request = MagicMock()
        request.headers = _FakeHeaders({"x-user-id": "bad"})
        from src.core.dependencies import get_optional_current_user
        result = await get_optional_current_user(request)
        assert result is None
