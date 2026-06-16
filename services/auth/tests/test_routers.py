"""Tests for Auth router endpoints + dependency injection."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.enums import UserRole, TokenPurpose
from src.core.dependencies import get_current_user, get_auth_service
from src.database import get_db
from src.routers.v1 import router as v1_router
from src.schemas.auth import UserResponse, TokenResponse, MessageResponse


# ── App fixture with overridden dependencies ─────────────────────

@pytest.fixture
def mock_auth_service():
    return AsyncMock()


@pytest.fixture
def mock_user():
    user = MagicMock()
    user.id = uuid.uuid4()
    user.username = "testuser"
    user.name = "Test User"
    user.email = "test@example.com"
    user.role = UserRole.MEMBER
    user.karma = 0
    user.is_verified = True
    user.avatar_url = None
    user.about = None
    user.created_at = datetime.now(timezone.utc)
    return user


@pytest.fixture
def client(mock_auth_service, mock_user):
    app = FastAPI()
    app.include_router(v1_router)

    app.dependency_overrides[get_db] = lambda: AsyncMock()
    app.dependency_overrides[get_auth_service] = lambda: mock_auth_service
    app.dependency_overrides[get_current_user] = lambda: mock_user

    return TestClient(app)


# ── Tests ────────────────────────────────────────────────────────


class TestRegisterRoute:
    def test_register_success(self, client, mock_auth_service, mock_user):
        mock_auth_service.register.return_value = UserResponse.model_validate(mock_user)
        resp = client.post("/v1/auth/register", json={
            "username": "john", "name": "John",
            "email": "john@example.com", "password": "pass1234",
        })
        assert resp.status_code == 201
        mock_auth_service.register.assert_awaited_once()


class TestLoginRoute:
    def test_login_success(self, client, mock_auth_service):
        mock_auth_service.login.return_value = TokenResponse(
            access_token="at", refresh_token="rt",
        )
        resp = client.post("/v1/auth/login", json={
            "email": "test@example.com", "password": "pass",
        })
        assert resp.status_code == 200
        assert resp.json()["access_token"] == "at"


class TestVerifyEmailRoute:
    def test_verify_success(self, client, mock_auth_service):
        mock_auth_service.verify_email.return_value = MessageResponse(message="Email verified successfully")
        resp = client.get("/v1/auth/verify-email", params={"token": "abc"})
        assert resp.status_code == 200


class TestRefreshRoute:
    def test_refresh_success(self, client, mock_auth_service):
        mock_auth_service.refresh.return_value = TokenResponse(
            access_token="new-at", refresh_token="new-rt",
        )
        resp = client.post("/v1/auth/refresh", json={"refresh_token": "old-rt"})
        assert resp.status_code == 200
        assert resp.json()["access_token"] == "new-at"


class TestLogoutRoute:
    def test_logout_success(self, client, mock_auth_service):
        mock_auth_service.logout.return_value = MessageResponse(message="Logged out successfully")
        resp = client.post(
            "/v1/auth/logout",
            json={"refresh_token": "rt"},
            headers={"Authorization": "Bearer fake-token"},
        )
        assert resp.status_code == 200


class TestForgotPasswordRoute:
    def test_forgot_password(self, client, mock_auth_service):
        mock_auth_service.forgot_password.return_value = MessageResponse(
            message="If that email exists, a reset link has been sent",
        )
        resp = client.post("/v1/auth/forgot-password", json={"email": "test@example.com"})
        assert resp.status_code == 200


class TestResetPasswordRoute:
    def test_validate_token(self, client, mock_auth_service):
        mock_auth_service.validate_reset_token.return_value = MessageResponse(message="Token is valid")
        resp = client.get("/v1/auth/reset-password", params={"token": "tok"})
        assert resp.status_code == 200

    def test_reset_password(self, client, mock_auth_service):
        mock_auth_service.reset_password.return_value = MessageResponse(message="Password reset successfully")
        resp = client.post("/v1/auth/reset-password", json={
            "token": "tok", "new_password": "newpass123",
        })
        assert resp.status_code == 200


# ── Test get_current_user dependency directly ────────────────────

class TestGetCurrentUser:
    @pytest.mark.asyncio
    @patch("src.core.dependencies.is_token_blacklisted", new_callable=AsyncMock, return_value=False)
    @patch("src.core.dependencies.decode_token")
    async def test_valid_token(self, mock_decode, mock_blacklist):
        uid = uuid.uuid4()
        mock_decode.return_value = {"sub": str(uid), "type": "access"}

        db = AsyncMock()
        fake_user = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake_user
        db.execute.return_value = mock_result

        creds = MagicMock()
        creds.credentials = "valid-token"

        result = await get_current_user(db, creds)
        assert result == fake_user

    @pytest.mark.asyncio
    @patch("src.core.dependencies.is_token_blacklisted", new_callable=AsyncMock, return_value=True)
    @patch("src.core.dependencies.decode_token")
    async def test_blacklisted_token(self, mock_decode, mock_blacklist):
        mock_decode.return_value = {"sub": "uid", "type": "access"}

        creds = MagicMock()
        creds.credentials = "blacklisted-token"

        with pytest.raises(Exception, match="Token has been revoked"):
            await get_current_user(AsyncMock(), creds)

    @pytest.mark.asyncio
    @patch("src.core.dependencies.is_token_blacklisted", new_callable=AsyncMock, return_value=False)
    @patch("src.core.dependencies.decode_token")
    async def test_no_sub_in_token(self, mock_decode, mock_blacklist):
        mock_decode.return_value = {"type": "access"}

        creds = MagicMock()
        creds.credentials = "token"

        with pytest.raises(Exception, match="Could not validate user"):
            await get_current_user(AsyncMock(), creds)

    @pytest.mark.asyncio
    @patch("src.core.dependencies.is_token_blacklisted", new_callable=AsyncMock, return_value=False)
    @patch("src.core.dependencies.decode_token")
    async def test_user_not_found(self, mock_decode, mock_blacklist):
        uid = uuid.uuid4()
        mock_decode.return_value = {"sub": str(uid), "type": "access"}

        db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result

        creds = MagicMock()
        creds.credentials = "valid-token"

        with pytest.raises(Exception, match="Could not validate user"):
            await get_current_user(db, creds)

    @pytest.mark.asyncio
    @patch("src.core.dependencies.decode_token", side_effect=Exception("bad"))
    async def test_jwt_error(self, mock_decode):
        from jose import JWTError
        with patch("src.core.dependencies.decode_token", side_effect=JWTError("bad")):
            creds = MagicMock()
            creds.credentials = "bad-token"
            with pytest.raises(Exception, match="Could not validate user"):
                await get_current_user(AsyncMock(), creds)
