"""Tests for User service business logic."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.schemas.user import UpdateProfileRequest, UserProfileResponse
from src.services.user import UserProfileService


def _make_service() -> UserProfileService:
    svc = UserProfileService(AsyncMock())
    svc.repo = AsyncMock()
    return svc


class TestGetProfile:
    @pytest.mark.asyncio
    @patch("src.services.user.get_cached", new_callable=AsyncMock, return_value=None)
    @patch("src.services.user.set_cached", new_callable=AsyncMock)
    async def test_cache_miss(self, mock_set, mock_get, fake_profile):
        svc = _make_service()
        svc.repo.get_by_id.return_value = fake_profile

        result = await svc.get_profile(fake_profile.id)
        assert isinstance(result, UserProfileResponse)
        assert result.username == "testuser"
        mock_set.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.services.user.get_cached", new_callable=AsyncMock)
    async def test_cache_hit(self, mock_get, fake_profile):
        cached = {
            "id": str(fake_profile.id),
            "username": "testuser",
            "name": "Test User",
            "about": "Hello world",
            "avatar_url": "https://example.com/avatar.png",
            "karma": 42,
            "created_at": fake_profile.created_at.isoformat(),
        }
        mock_get.return_value = cached
        svc = _make_service()

        result = await svc.get_profile(fake_profile.id)
        assert result.username == "testuser"
        svc.repo.get_by_id.assert_not_awaited()

    @pytest.mark.asyncio
    @patch("src.services.user.get_cached", new_callable=AsyncMock, return_value=None)
    async def test_not_found(self, mock_get):
        svc = _make_service()
        svc.repo.get_by_id.return_value = None

        with pytest.raises(Exception):
            await svc.get_profile(uuid.uuid4())


class TestGetProfileByUsername:
    @pytest.mark.asyncio
    @patch("src.services.user.get_cached", new_callable=AsyncMock, return_value=None)
    @patch("src.services.user.set_cached", new_callable=AsyncMock)
    async def test_found(self, mock_set, mock_get, fake_profile):
        svc = _make_service()
        svc.repo.get_by_username.return_value = fake_profile

        result = await svc.get_profile_by_username("testuser")
        assert result.username == "testuser"

    @pytest.mark.asyncio
    @patch("src.services.user.get_cached", new_callable=AsyncMock, return_value=None)
    async def test_not_found(self, mock_get):
        svc = _make_service()
        svc.repo.get_by_username.return_value = None

        with pytest.raises(Exception):
            await svc.get_profile_by_username("ghost")


class TestUpdateProfile:
    @pytest.mark.asyncio
    @patch("src.services.user.publish_user_updated", new_callable=AsyncMock)
    @patch("src.services.user.invalidate", new_callable=AsyncMock)
    async def test_success(self, mock_inv, mock_pub, fake_profile):
        svc = _make_service()
        svc.repo.get_by_id.return_value = fake_profile

        updated = MagicMock()
        updated.id = fake_profile.id
        updated.username = "testuser"
        updated.name = "New Name"
        updated.about = "New bio"
        updated.avatar_url = fake_profile.avatar_url
        updated.karma = fake_profile.karma
        updated.created_at = fake_profile.created_at
        svc.repo.update.return_value = updated

        data = UpdateProfileRequest(name="New Name", about="New bio")
        result = await svc.update_profile(fake_profile.id, data)

        assert result.name == "New Name"
        mock_pub.assert_awaited_once()
        mock_inv.assert_awaited()

    @pytest.mark.asyncio
    async def test_not_found(self):
        svc = _make_service()
        svc.repo.get_by_id.return_value = None

        with pytest.raises(Exception):
            await svc.update_profile(uuid.uuid4(), UpdateProfileRequest(name="x"))


class TestCreateProfile:
    @pytest.mark.asyncio
    async def test_success(self, fake_profile):
        svc = _make_service()
        svc.repo.get_by_id.return_value = None  # doesn't exist yet

        await svc.create_profile(
            user_id=fake_profile.id,
            username="testuser",
            name="Test User",
        )
        svc.repo.create.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_already_exists(self, fake_profile):
        svc = _make_service()
        svc.repo.get_by_id.return_value = fake_profile  # exists

        await svc.create_profile(
            user_id=fake_profile.id,
            username="testuser",
            name="Test User",
        )
        svc.repo.create.assert_not_awaited()
