"""Tests for User service router endpoints."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.dependencies import get_current_user, get_user_service
from src.database import get_db
from src.routers.v1 import router as v1_router
from src.schemas.user import UserProfileResponse


@pytest.fixture
def mock_service():
    return AsyncMock()


@pytest.fixture
def user_id():
    return uuid.uuid4()


@pytest.fixture
def client(mock_service, user_id):
    app = FastAPI()
    app.include_router(v1_router)
    app.dependency_overrides[get_db] = lambda: AsyncMock()
    app.dependency_overrides[get_user_service] = lambda: mock_service
    app.dependency_overrides[get_current_user] = lambda: user_id
    return TestClient(app)


@pytest.fixture
def profile_response(user_id):
    return UserProfileResponse(
        id=user_id, username="testuser", name="Test User",
        about="Hi", avatar_url=None, karma=42,
        created_at=datetime.now(timezone.utc),
    )


class TestGetMyProfile:
    def test_success(self, client, mock_service, profile_response):
        mock_service.get_profile.return_value = profile_response
        resp = client.get("/v1/users/me")
        assert resp.status_code == 200
        assert resp.json()["username"] == "testuser"


class TestUpdateMyProfile:
    def test_success(self, client, mock_service, profile_response):
        mock_service.update_profile.return_value = profile_response
        resp = client.put("/v1/users/me", json={"name": "New Name"})
        assert resp.status_code == 200


class TestGetUserByUsername:
    def test_success(self, client, mock_service, profile_response):
        mock_service.get_profile_by_username.return_value = profile_response
        resp = client.get("/v1/users/johndoe")
        assert resp.status_code == 200
