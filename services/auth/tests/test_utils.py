"""Tests for Auth service utility modules (security, redis)."""
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from src.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token


# ── security ────────────────────────────────────────────────────


class TestSecurity:
    def test_hash_password(self):
        hashed = hash_password("mysecret")
        assert hashed != "mysecret"
        assert hashed.startswith("$2b$")

    def test_verify_password_correct(self):
        hashed = hash_password("mysecret")
        assert verify_password("mysecret", hashed) is True

    def test_verify_password_wrong(self):
        hashed = hash_password("mysecret")
        assert verify_password("wrong", hashed) is False

    def test_create_access_token(self):
        token = create_access_token("user-id-123", "member", "johndoe", "")
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_access_token_with_avatar(self):
        token = create_access_token("user-id-123", "member", "johndoe", "https://img.com/a.png")
        payload = decode_token(token)
        assert payload["avatar_url"] == "https://img.com/a.png"
        assert payload["type"] == "access"

    def test_create_refresh_token(self):
        token = create_refresh_token("user-id-123")
        assert isinstance(token, str)
        payload = decode_token(token)
        assert payload["sub"] == "user-id-123"
        assert payload["type"] == "refresh"

    def test_decode_token(self):
        token = create_access_token("uid", "admin", "admin_user")
        payload = decode_token(token)
        assert payload["sub"] == "uid"
        assert payload["role"] == "admin"
        assert payload["username"] == "admin_user"

    def test_decode_invalid_token(self):
        from jose import JWTError
        with pytest.raises(JWTError):
            decode_token("invalid.token.here")


# ── redis ───────────────────────────────────────────────────────


class TestRedis:
    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_blacklist_token(self, mock_get_redis):
        from src.core.redis import blacklist_token
        mock_redis = AsyncMock()
        mock_get_redis.return_value = mock_redis

        await blacklist_token("some-token", 3600)
        mock_redis.setex.assert_awaited_once_with("blacklist:some-token", 3600, "1")

    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_blacklist_token_no_ttl(self, mock_get_redis):
        from src.core.redis import blacklist_token
        mock_redis = AsyncMock()
        mock_get_redis.return_value = mock_redis

        await blacklist_token("some-token", 0)
        mock_redis.setex.assert_not_awaited()

    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_is_token_blacklisted_true(self, mock_get_redis):
        from src.core.redis import is_token_blacklisted
        mock_redis = AsyncMock()
        mock_redis.exists.return_value = 1
        mock_get_redis.return_value = mock_redis

        result = await is_token_blacklisted("some-token")
        assert result is True

    @pytest.mark.asyncio
    @patch("src.core.redis.get_redis")
    async def test_is_token_blacklisted_false(self, mock_get_redis):
        from src.core.redis import is_token_blacklisted
        mock_redis = AsyncMock()
        mock_redis.exists.return_value = 0
        mock_get_redis.return_value = mock_redis

        result = await is_token_blacklisted("some-token")
        assert result is False
