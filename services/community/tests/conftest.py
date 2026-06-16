import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.core.enums import CommunityType, CommunityRole, MemberStatus


@pytest.fixture
def creator_id():
    return uuid.uuid4()


@pytest.fixture
def fake_community(creator_id):
    c = MagicMock()
    c.id = uuid.uuid4()
    c.title = "Test Community"
    c.slug = "test-community"
    c.description = "A test community"
    c.rules = "Be nice"
    c.creator_id = creator_id
    c.avatar_url = None
    c.community_type = CommunityType.PUBLIC
    c.karma_threshold = 0
    c.member_count = 1
    c.post_count = 0
    c.health_score = None
    c.is_active = True
    c.created_at = datetime.now(timezone.utc)
    return c


@pytest.fixture
def fake_member(creator_id):
    m = MagicMock()
    m.id = uuid.uuid4()
    m.user_id = creator_id
    m.community_id = uuid.uuid4()
    m.role = CommunityRole.CREATOR
    m.status = MemberStatus.ACTIVE
    m.username = "creator"
    m.avatar_url = None
    m.joined_at = datetime.now(timezone.utc)
    return m


@pytest.fixture
def mock_db():
    return AsyncMock()
