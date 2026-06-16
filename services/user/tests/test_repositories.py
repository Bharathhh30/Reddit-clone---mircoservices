"""Tests for User service repositories."""
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.repositories.user_profile import UserProfileRepository
from src.schemas.user import UpdateProfileRequest


class TestUserProfileRepository:
    @pytest.mark.asyncio
    async def test_create(self):
        db = AsyncMock()
        repo = UserProfileRepository(db)
        uid = uuid.uuid4()

        result = await repo.create(uid, "john", "John")
        db.add.assert_called_once()
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_id(self):
        db = AsyncMock()
        repo = UserProfileRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result

        result = await repo.get_by_id(uuid.uuid4())
        assert result == fake

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self):
        db = AsyncMock()
        repo = UserProfileRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        result = await repo.get_by_id(uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_username(self):
        db = AsyncMock()
        repo = UserProfileRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result

        result = await repo.get_by_username("john")
        assert result == fake

    @pytest.mark.asyncio
    async def test_update(self):
        db = AsyncMock()
        repo = UserProfileRepository(db)
        uid = uuid.uuid4()
        data = UpdateProfileRequest(name="New Name")

        # Mock the internal get_by_id call after update
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result

        result = await repo.update(uid, data)
        assert db.execute.await_count == 2  # update + get_by_id
        db.commit.assert_awaited_once()
