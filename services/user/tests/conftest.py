import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def fake_profile():
    profile = MagicMock()
    profile.id = uuid.uuid4()
    profile.username = "testuser"
    profile.name = "Test User"
    profile.about = "Hello world"
    profile.avatar_url = "https://example.com/avatar.png"
    profile.karma = 42
    profile.created_at = datetime.now(timezone.utc)
    profile.updated_at = datetime.now(timezone.utc)
    return profile


@pytest.fixture
def mock_db():
    return AsyncMock()
