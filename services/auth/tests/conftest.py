import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.core.enums import UserRole, TokenPurpose


@pytest.fixture
def fake_user():
    """A mock user row with ORM-compatible attributes."""
    user = MagicMock()
    user.id = uuid.uuid4()
    user.username = "testuser"
    user.name = "Test User"
    user.email = "test@example.com"
    user.hashed_password = "$2b$12$hashedpassword"
    user.role = UserRole.MEMBER
    user.karma = 0
    user.about = None
    user.avatar_url = None
    user.is_active = True
    user.is_verified = True
    user.created_at = datetime.now(timezone.utc)
    return user


@pytest.fixture
def unverified_user(fake_user):
    fake_user.is_verified = False
    return fake_user


@pytest.fixture
def fake_email_token():
    token = MagicMock()
    token.id = uuid.uuid4()
    token.token = "valid-token-abc"
    token.user_id = uuid.uuid4()
    token.purpose = TokenPurpose.EMAIL_VERIFICATION
    token.is_used = False
    token.expires_at = datetime(2099, 1, 1, tzinfo=timezone.utc)
    return token


@pytest.fixture
def fake_refresh_token():
    token = MagicMock()
    token.id = uuid.uuid4()
    token.token = "refresh-token-xyz"
    token.user_id = uuid.uuid4()
    token.is_revoked = False
    token.expires_at = datetime(2099, 1, 1, tzinfo=timezone.utc)
    return token


@pytest.fixture
def mock_db():
    return AsyncMock()
