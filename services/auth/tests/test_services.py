"""Tests for Auth service business logic."""
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.enums import UserRole, TokenPurpose
from src.schemas.auth import RegisterRequest, LoginRequest, TokenResponse, MessageResponse, UserResponse
from src.services.auth import AuthService


# ── helpers ──────────────────────────────────────────────────────

def _make_service(db=None) -> tuple[AuthService, MagicMock]:
    db = db or AsyncMock()
    svc = AuthService(db)
    svc.user_repo = AsyncMock()
    svc.email_token_repo = AsyncMock()
    svc.refresh_token_repo = AsyncMock()
    return svc, db


# ── register ─────────────────────────────────────────────────────

class TestRegister:
    @pytest.mark.asyncio
    @patch("src.services.auth.publish_user_created", new_callable=AsyncMock)
    async def test_register_success(self, mock_publish):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = None
        svc.user_repo.get_by_username.return_value = None

        fake_user = MagicMock()
        fake_user.id = uuid.uuid4()
        fake_user.username = "john"
        fake_user.name = "John"
        fake_user.email = "john@example.com"
        fake_user.role = UserRole.MEMBER
        fake_user.karma = 0
        fake_user.is_verified = False
        fake_user.avatar_url = None
        fake_user.about = None
        fake_user.created_at = datetime.now(timezone.utc)
        svc.user_repo.create.return_value = fake_user

        bg = MagicMock()
        data = RegisterRequest(
            username="john", name="John",
            email="john@example.com", password="password123",
        )
        result = await svc.register(data, bg)

        assert isinstance(result, UserResponse)
        assert result.username == "john"
        svc.user_repo.create.assert_awaited_once()
        svc.email_token_repo.create.assert_awaited_once()
        bg.add_task.assert_called_once()
        mock_publish.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = MagicMock()  # exists

        bg = MagicMock()
        data = RegisterRequest(
            username="john", name="John",
            email="john@example.com", password="pass",
        )
        with pytest.raises(Exception, match="Email already registered"):
            await svc.register(data, bg)

    @pytest.mark.asyncio
    async def test_register_duplicate_username(self):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = None
        svc.user_repo.get_by_username.return_value = MagicMock()

        bg = MagicMock()
        data = RegisterRequest(
            username="john", name="John",
            email="john@example.com", password="pass",
        )
        with pytest.raises(Exception, match="Username already taken"):
            await svc.register(data, bg)


# ── verify_email ─────────────────────────────────────────────────

class TestVerifyEmail:
    @pytest.mark.asyncio
    async def test_success(self, fake_email_token):
        svc, _ = _make_service()
        svc.email_token_repo.get_by_token.return_value = fake_email_token

        result = await svc.verify_email("valid-token-abc")
        assert result.message == "Email verified successfully"
        svc.email_token_repo.mark_used.assert_awaited_once()
        svc.user_repo.update_verified.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_invalid_token(self):
        svc, _ = _make_service()
        svc.email_token_repo.get_by_token.return_value = None

        with pytest.raises(Exception, match="Invalid token"):
            await svc.verify_email("bad")

    @pytest.mark.asyncio
    async def test_already_used(self, fake_email_token):
        svc, _ = _make_service()
        fake_email_token.is_used = True
        svc.email_token_repo.get_by_token.return_value = fake_email_token

        with pytest.raises(Exception, match="Token already used"):
            await svc.verify_email("tok")

    @pytest.mark.asyncio
    async def test_wrong_purpose(self, fake_email_token):
        svc, _ = _make_service()
        fake_email_token.purpose = TokenPurpose.PASSWORD_RESET
        svc.email_token_repo.get_by_token.return_value = fake_email_token

        with pytest.raises(Exception, match="Wrong token purpose"):
            await svc.verify_email("tok")

    @pytest.mark.asyncio
    async def test_expired_token(self, fake_email_token):
        svc, _ = _make_service()
        fake_email_token.expires_at = datetime(2000, 1, 1, tzinfo=timezone.utc)
        svc.email_token_repo.get_by_token.return_value = fake_email_token

        with pytest.raises(Exception, match="Token expired"):
            await svc.verify_email("tok")


# ── login ────────────────────────────────────────────────────────

class TestLogin:
    @pytest.mark.asyncio
    @patch("src.services.auth.create_access_token", return_value="access-tok")
    @patch("src.services.auth.create_refresh_token", return_value="refresh-tok")
    async def test_login_success(self, mock_rt, mock_at, fake_user):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = fake_user

        with patch("src.services.auth.verify_password", return_value=True):
            result = await svc.login(LoginRequest(email="test@example.com", password="pass"))

        assert isinstance(result, TokenResponse)
        assert result.access_token == "access-tok"
        assert result.refresh_token == "refresh-tok"

    @pytest.mark.asyncio
    async def test_login_invalid_credentials(self):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = None

        with pytest.raises(Exception, match="Invalid credentials"):
            await svc.login(LoginRequest(email="no@example.com", password="x"))

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, fake_user):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = fake_user

        with patch("src.services.auth.verify_password", return_value=False):
            with pytest.raises(Exception, match="Invalid credentials"):
                await svc.login(LoginRequest(email="test@example.com", password="wrong"))

    @pytest.mark.asyncio
    async def test_login_unverified(self, unverified_user):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = unverified_user

        with patch("src.services.auth.verify_password", return_value=True):
            with pytest.raises(Exception, match="Email not verified"):
                await svc.login(LoginRequest(email="test@example.com", password="pass"))


# ── refresh ──────────────────────────────────────────────────────

class TestRefresh:
    @pytest.mark.asyncio
    @patch("src.services.auth.create_access_token", return_value="new-at")
    @patch("src.services.auth.create_refresh_token", return_value="new-rt")
    async def test_refresh_success(self, mock_rt, mock_at, fake_user, fake_refresh_token):
        svc, _ = _make_service()
        fake_refresh_token.user_id = fake_user.id
        svc.refresh_token_repo.get_by_token.return_value = fake_refresh_token
        svc.user_repo.get_by_id.return_value = fake_user

        result = await svc.refresh("refresh-token-xyz")
        assert result.access_token == "new-at"
        assert result.refresh_token == "new-rt"
        svc.refresh_token_repo.revoke.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_refresh_invalid_token(self):
        svc, _ = _make_service()
        svc.refresh_token_repo.get_by_token.return_value = None

        with pytest.raises(Exception, match="Invalid refresh token"):
            await svc.refresh("bad-token")

    @pytest.mark.asyncio
    async def test_refresh_revoked_token(self, fake_refresh_token):
        svc, _ = _make_service()
        fake_refresh_token.is_revoked = True
        svc.refresh_token_repo.get_by_token.return_value = fake_refresh_token

        with pytest.raises(Exception, match="Invalid refresh token"):
            await svc.refresh("revoked")

    @pytest.mark.asyncio
    async def test_refresh_expired_token(self, fake_refresh_token):
        svc, _ = _make_service()
        fake_refresh_token.expires_at = datetime(2000, 1, 1, tzinfo=timezone.utc)
        svc.refresh_token_repo.get_by_token.return_value = fake_refresh_token

        with pytest.raises(Exception, match="Refresh token expired"):
            await svc.refresh("expired")


# ── logout ───────────────────────────────────────────────────────

class TestLogout:
    @pytest.mark.asyncio
    @patch("src.services.auth.blacklist_token", new_callable=AsyncMock)
    async def test_logout_success(self, mock_blacklist, fake_refresh_token):
        svc, _ = _make_service()
        svc.refresh_token_repo.get_by_token.return_value = fake_refresh_token

        with patch("src.core.security.decode_token", return_value={"exp": int(datetime.now(timezone.utc).timestamp()) + 3600}):
            result = await svc.logout("refresh-tok", "access-tok")

        assert result.message == "Logged out successfully"
        svc.refresh_token_repo.revoke.assert_awaited_once()


# ── forgot_password ──────────────────────────────────────────────

class TestForgotPassword:
    @pytest.mark.asyncio
    async def test_existing_user(self, fake_user):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = fake_user
        bg = MagicMock()

        result = await svc.forgot_password("test@example.com", bg)
        assert "reset link" in result.message
        svc.email_token_repo.create.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_nonexistent_email(self):
        svc, _ = _make_service()
        svc.user_repo.get_by_email.return_value = None
        bg = MagicMock()

        result = await svc.forgot_password("ghost@example.com", bg)
        assert "reset link" in result.message  # doesn't reveal non-existence


# ── reset_password ───────────────────────────────────────────────

class TestResetPassword:
    @pytest.mark.asyncio
    async def test_success(self):
        svc, _ = _make_service()
        tok = MagicMock()
        tok.id = uuid.uuid4()
        tok.user_id = uuid.uuid4()
        tok.is_used = False
        tok.purpose = TokenPurpose.PASSWORD_RESET
        tok.expires_at = datetime(2099, 1, 1, tzinfo=timezone.utc)
        svc.email_token_repo.get_by_token.return_value = tok

        result = await svc.reset_password("tok", "newpass")
        assert result.message == "Password reset successfully"
        svc.user_repo.update_password.assert_awaited_once()
        svc.email_token_repo.mark_used.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_invalid_token(self):
        svc, _ = _make_service()
        svc.email_token_repo.get_by_token.return_value = None

        with pytest.raises(Exception, match="Invalid token"):
            await svc.reset_password("bad", "newpass")

    @pytest.mark.asyncio
    async def test_used_token(self):
        svc, _ = _make_service()
        tok = MagicMock()
        tok.is_used = True
        svc.email_token_repo.get_by_token.return_value = tok

        with pytest.raises(Exception, match="Token already used"):
            await svc.reset_password("tok", "newpass")


# ── validate_reset_token ────────────────────────────────────────

class TestValidateResetToken:
    @pytest.mark.asyncio
    async def test_valid(self):
        svc, _ = _make_service()
        tok = MagicMock()
        tok.is_used = False
        tok.purpose = TokenPurpose.PASSWORD_RESET
        tok.expires_at = datetime(2099, 1, 1, tzinfo=timezone.utc)
        svc.email_token_repo.get_by_token.return_value = tok

        result = await svc.validate_reset_token("tok")
        assert "valid" in result.message.lower()

    @pytest.mark.asyncio
    async def test_invalid(self):
        svc, _ = _make_service()
        svc.email_token_repo.get_by_token.return_value = None

        with pytest.raises(Exception, match="Invalid or already used token"):
            await svc.validate_reset_token("bad")
