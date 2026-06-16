"""Tests for Platform service core utils: redis, connection_manager, dependencies, base consumer."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.connection_manager import ConnectionManager
from src.consumers.base import parse_dt


# ═══════════════════════════════════════════════════════════════
#  parse_dt
# ═══════════════════════════════════════════════════════════════

class TestParseDt:
    def test_valid(self):
        result = parse_dt("2025-01-01T12:00:00")
        assert result is not None
        assert result.tzinfo is None

    def test_with_tz(self):
        result = parse_dt("2025-01-01T12:00:00+00:00")
        assert result is not None
        assert result.tzinfo is None

    def test_none(self):
        assert parse_dt(None) is None

    def test_empty(self):
        assert parse_dt("") is None


# ═══════════════════════════════════════════════════════════════
#  ConnectionManager
# ═══════════════════════════════════════════════════════════════

class TestConnectionManager:
    @pytest.mark.asyncio
    async def test_connect(self):
        mgr = ConnectionManager()
        ws = AsyncMock()
        ws.client = "test_client"
        await mgr.connect("room1", ws)
        assert "room1" in mgr._rooms
        ws.accept.assert_awaited_once()

    def test_disconnect(self):
        mgr = ConnectionManager()
        ws = MagicMock()
        ws.client = "test_client"
        mgr._rooms["room1"] = {ws}
        mgr.disconnect("room1", ws)
        assert "room1" not in mgr._rooms  # removed since empty

    def test_disconnect_room_not_empty(self):
        mgr = ConnectionManager()
        ws1 = MagicMock()
        ws1.client = "c1"
        ws2 = MagicMock()
        ws2.client = "c2"
        mgr._rooms["room1"] = {ws1, ws2}
        mgr.disconnect("room1", ws1)
        assert "room1" in mgr._rooms
        assert len(mgr._rooms["room1"]) == 1

    def test_disconnect_nonexistent_room(self):
        mgr = ConnectionManager()
        ws = MagicMock()
        mgr.disconnect("no_room", ws)  # should not raise

    @pytest.mark.asyncio
    async def test_broadcast_no_clients(self):
        mgr = ConnectionManager()
        await mgr.broadcast("empty_room", {"type": "test"})

    @pytest.mark.asyncio
    async def test_broadcast_success(self):
        mgr = ConnectionManager()
        ws = AsyncMock()
        ws.client = "c1"
        mgr._rooms["room1"] = {ws}
        await mgr.broadcast("room1", {"type": "test"})
        ws.send_json.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_broadcast_failure_disconnects(self):
        mgr = ConnectionManager()
        ws = AsyncMock()
        ws.client = "c1"
        ws.send_json.side_effect = Exception("broken")
        mgr._rooms["room1"] = {ws}
        await mgr.broadcast("room1", {"type": "test"})
        # ws should have been disconnected
        assert "room1" not in mgr._rooms

    def test_dump_rooms_empty(self):
        mgr = ConnectionManager()
        mgr._dump_rooms()  # should not raise

    def test_dump_rooms_with_clients(self):
        mgr = ConnectionManager()
        ws = MagicMock()
        ws.client = "c1"
        mgr._rooms["room1"] = {ws}
        mgr._dump_rooms()


# ═══════════════════════════════════════════════════════════════
#  Redis
# ═══════════════════════════════════════════════════════════════

class TestRedis:
    def test_get_redis_singleton(self):
        import src.core.redis as redis_mod
        old = redis_mod._redis_client
        try:
            redis_mod._redis_client = None
            with patch("src.core.redis.aioredis.from_url") as mock_from:
                mock_from.return_value = MagicMock()
                r = redis_mod.get_redis()
                assert r is not None
                r2 = redis_mod.get_redis()
                assert r2 is r
        finally:
            redis_mod._redis_client = old

    @pytest.mark.asyncio
    async def test_is_token_blacklisted(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_r.exists.return_value = 1
            mock_get.return_value = mock_r
            from src.core.redis import is_token_blacklisted
            assert await is_token_blacklisted("tok") is True

    @pytest.mark.asyncio
    async def test_is_processed_true(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_r.exists.return_value = 1
            mock_get.return_value = mock_r
            from src.core.redis import is_processed
            assert await is_processed("event1") is True

    @pytest.mark.asyncio
    async def test_is_processed_false(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_r.exists.return_value = 0
            mock_get.return_value = mock_r
            from src.core.redis import is_processed
            assert await is_processed("event1") is False

    @pytest.mark.asyncio
    async def test_mark_processed(self):
        with patch("src.core.redis.get_redis") as mock_get:
            mock_r = AsyncMock()
            mock_get.return_value = mock_r
            from src.core.redis import mark_processed
            await mark_processed("event1")
            mock_r.set.assert_awaited_once()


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
        request.headers = _FakeHeaders({"x-user-id": str(uid)})
        from src.core.dependencies import get_current_user
        result = await get_current_user(request)
        assert result == uid

    @pytest.mark.asyncio
    async def test_get_current_user_missing(self):
        request = MagicMock()
        request.headers = _FakeHeaders({})
        from src.core.dependencies import get_current_user
        with pytest.raises(Exception, match="Not authenticated"):
            await get_current_user(request)

    @pytest.mark.asyncio
    async def test_get_current_user_invalid(self):
        request = MagicMock()
        request.headers = _FakeHeaders({"x-user-id": "bad"})
        from src.core.dependencies import get_current_user
        with pytest.raises(Exception, match="Invalid user identity"):
            await get_current_user(request)
