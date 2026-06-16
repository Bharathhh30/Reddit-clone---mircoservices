"""Tests for Auth service repositories."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.enums import UserRole, TokenPurpose
from src.repositories.user import UserRepository
from src.repositories.email_token import EmailTokenRepository
from src.repositories.refresh_token import RefreshTokenRepository


# ── UserRepository ──────────────────────────────────────────────


class TestUserRepository:
    @pytest.mark.asyncio
    async def test_create(self):
        db = AsyncMock()
        repo = UserRepository(db)
        data = MagicMock()
        data.username = "john"
        data.name = "John"
        data.email = "john@example.com"

        result = await repo.create(data, "hashed_pw")

        db.add.assert_called_once()
        db.commit.assert_awaited_once()
        db.refresh.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_id(self):
        db = AsyncMock()
        repo = UserRepository(db)
        fake_user = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_user
        db.execute.return_value = mock_result

        result = await repo.get_by_id(uuid.uuid4())
        assert result == fake_user

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self):
        db = AsyncMock()
        repo = UserRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        result = await repo.get_by_id(uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_email(self):
        db = AsyncMock()
        repo = UserRepository(db)
        fake_user = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_user
        db.execute.return_value = mock_result

        result = await repo.get_by_email("test@example.com")
        assert result == fake_user

    @pytest.mark.asyncio
    async def test_get_by_username(self):
        db = AsyncMock()
        repo = UserRepository(db)
        fake_user = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_user
        db.execute.return_value = mock_result

        result = await repo.get_by_username("john")
        assert result == fake_user

    @pytest.mark.asyncio
    async def test_update_verified(self):
        db = AsyncMock()
        repo = UserRepository(db)
        fake_user = MagicMock()
        fake_user.is_verified = False
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_user
        db.execute.return_value = mock_result

        await repo.update_verified(uuid.uuid4())
        assert fake_user.is_verified is True
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_verified_not_found(self):
        db = AsyncMock()
        repo = UserRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        result = await repo.update_verified(uuid.uuid4())
        assert result is None
        db.commit.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_update_password(self):
        db = AsyncMock()
        repo = UserRepository(db)
        fake_user = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_user
        db.execute.return_value = mock_result

        result = await repo.update_password(uuid.uuid4(), "new_hashed")
        assert fake_user.hashed_password == "new_hashed"
        db.commit.assert_awaited_once()
        db.refresh.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_password_not_found(self):
        db = AsyncMock()
        repo = UserRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        result = await repo.update_password(uuid.uuid4(), "new_hashed")
        assert result is None

    @pytest.mark.asyncio
    async def test_update_role(self):
        db = AsyncMock()
        repo = UserRepository(db)
        fake_user = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_user
        db.execute.return_value = mock_result

        result = await repo.update_role(uuid.uuid4(), UserRole.ADMIN)
        assert fake_user.role == UserRole.ADMIN
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_role_not_found(self):
        db = AsyncMock()
        repo = UserRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        result = await repo.update_role(uuid.uuid4(), UserRole.ADMIN)
        assert result is None


# ── EmailTokenRepository ────────────────────────────────────────


class TestEmailTokenRepository:
    @pytest.mark.asyncio
    async def test_create(self):
        db = AsyncMock()
        repo = EmailTokenRepository(db)

        result = await repo.create(
            uuid.uuid4(), "token-str", TokenPurpose.EMAIL_VERIFICATION,
            datetime(2099, 1, 1, tzinfo=timezone.utc),
        )
        db.add.assert_called_once()
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_token(self):
        db = AsyncMock()
        repo = EmailTokenRepository(db)
        fake_token = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_token
        db.execute.return_value = mock_result

        result = await repo.get_by_token("some-token")
        assert result == fake_token

    @pytest.mark.asyncio
    async def test_mark_used(self):
        db = AsyncMock()
        repo = EmailTokenRepository(db)
        fake_token = MagicMock()
        fake_token.is_used = False
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_token
        db.execute.return_value = mock_result

        await repo.mark_used(uuid.uuid4())
        assert fake_token.is_used is True
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_expired(self):
        db = AsyncMock()
        repo = EmailTokenRepository(db)

        await repo.delete_expired()
        db.execute.assert_awaited_once()
        db.commit.assert_awaited_once()


# ── RefreshTokenRepository ──────────────────────────────────────


class TestRefreshTokenRepository:
    @pytest.mark.asyncio
    async def test_create(self):
        db = AsyncMock()
        repo = RefreshTokenRepository(db)

        result = await repo.create(
            uuid.uuid4(), "refresh-str",
            datetime(2099, 1, 1, tzinfo=timezone.utc),
        )
        db.add.assert_called_once()
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_token(self):
        db = AsyncMock()
        repo = RefreshTokenRepository(db)
        fake_token = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_token
        db.execute.return_value = mock_result

        result = await repo.get_by_token("refresh-str")
        assert result == fake_token

    @pytest.mark.asyncio
    async def test_revoke(self):
        db = AsyncMock()
        repo = RefreshTokenRepository(db)
        fake_token = MagicMock()
        fake_token.is_revoked = False
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_token
        db.execute.return_value = mock_result

        await repo.revoke(uuid.uuid4())
        assert fake_token.is_revoked is True
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_revoke_not_found(self):
        db = AsyncMock()
        repo = RefreshTokenRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        result = await repo.revoke(uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_revoke_all_for_user(self):
        db = AsyncMock()
        repo = RefreshTokenRepository(db)

        await repo.revoke_all_for_user(uuid.uuid4())
        db.execute.assert_awaited_once()
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_expired(self):
        db = AsyncMock()
        repo = RefreshTokenRepository(db)

        await repo.delete_expired()
        db.execute.assert_awaited_once()
        db.commit.assert_awaited_once()
