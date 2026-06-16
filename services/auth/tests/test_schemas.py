"""Tests for Auth service Pydantic schemas."""
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    VerifyEmailRequest,
    ForgetPasswordRequest,
    ResetPasswordRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserResponse,
    MessageResponse,
    UserCreateRequest,
)
from src.core.enums import UserRole


# ── RegisterRequest ──────────────────────────────────────────────

class TestRegisterRequest:
    def test_valid(self):
        req = RegisterRequest(
            username="john", name="John Doe",
            email="john@example.com", password="secret123",
        )
        assert req.username == "john"
        assert req.email == "john@example.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            RegisterRequest(
                username="john", name="John Doe",
                email="not-an-email", password="secret",
            )

    def test_missing_fields(self):
        with pytest.raises(ValidationError):
            RegisterRequest(username="john")  # type: ignore[call-arg]


# ── UserCreateRequest ───────────────────────────────────────────

class TestUserCreateRequest:
    def test_valid(self):
        req = UserCreateRequest(
            username="alice", name="Alice", email="a@b.com",
        )
        assert req.username == "alice"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UserCreateRequest(username="alice", name="Alice", email="bad")


# ── LoginRequest ─────────────────────────────────────────────────

class TestLoginRequest:
    def test_valid(self):
        req = LoginRequest(email="user@example.com", password="pass123")
        assert req.email == "user@example.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            LoginRequest(email="nope", password="pass")


# ── VerifyEmailRequest ───────────────────────────────────────────

class TestVerifyEmailRequest:
    def test_valid(self):
        req = VerifyEmailRequest(token="abc123")
        assert req.token == "abc123"

    def test_missing_token(self):
        with pytest.raises(ValidationError):
            VerifyEmailRequest()  # type: ignore[call-arg]


# ── ForgetPasswordRequest ───────────────────────────────────────

class TestForgetPasswordRequest:
    def test_valid(self):
        req = ForgetPasswordRequest(email="a@b.com")
        assert req.email == "a@b.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            ForgetPasswordRequest(email="bad")


# ── ResetPasswordRequest ────────────────────────────────────────

class TestResetPasswordRequest:
    def test_valid(self):
        req = ResetPasswordRequest(token="tok", new_password="newpass")
        assert req.new_password == "newpass"

    def test_missing_password(self):
        with pytest.raises(ValidationError):
            ResetPasswordRequest(token="tok")  # type: ignore[call-arg]


# ── RefreshTokenRequest ─────────────────────────────────────────

class TestRefreshTokenRequest:
    def test_valid(self):
        req = RefreshTokenRequest(refresh_token="rt-123")
        assert req.refresh_token == "rt-123"


# ── TokenResponse ───────────────────────────────────────────────

class TestTokenResponse:
    def test_defaults(self):
        resp = TokenResponse(access_token="at", refresh_token="rt")
        assert resp.token_type == "bearer"

    def test_custom_type(self):
        resp = TokenResponse(
            access_token="at", refresh_token="rt", token_type="mac",
        )
        assert resp.token_type == "mac"


# ── UserResponse ─────────────────────────────────────────────────

class TestUserResponse:
    def test_valid(self):
        uid = uuid.uuid4()
        now = datetime.now(timezone.utc)
        resp = UserResponse(
            id=uid, username="u", name="N", email="u@e.com",
            role=UserRole.MEMBER, karma=10, is_verified=True,
            created_at=now,
        )
        assert resp.id == uid
        assert resp.role == UserRole.MEMBER

    def test_from_attributes(self):
        """UserResponse can be built from an ORM-like object."""
        from unittest.mock import MagicMock

        obj = MagicMock()
        obj.id = uuid.uuid4()
        obj.username = "u"
        obj.name = "N"
        obj.email = "u@e.com"
        obj.role = UserRole.ADMIN
        obj.karma = 5
        obj.is_verified = False
        obj.created_at = datetime.now(timezone.utc)
        resp = UserResponse.model_validate(obj)
        assert resp.role == UserRole.ADMIN

    def test_invalid_role(self):
        with pytest.raises(ValidationError):
            UserResponse(
                id=uuid.uuid4(), username="u", name="N",
                email="u@e.com", role="SUPERADMIN",  # invalid
                karma=0, is_verified=True,
                created_at=datetime.now(timezone.utc),
            )


# ── MessageResponse ─────────────────────────────────────────────

class TestMessageResponse:
    def test_valid(self):
        resp = MessageResponse(message="ok")
        assert resp.message == "ok"
