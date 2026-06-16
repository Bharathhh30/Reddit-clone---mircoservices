import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.core.enums import NotificationType


@pytest.fixture
def user_id():
    return uuid.uuid4()


@pytest.fixture
def fake_notification(user_id):
    n = MagicMock()
    n.id = uuid.uuid4()
    n.recipient_id = user_id
    n.actor_id = uuid.uuid4()
    n.notification_type = NotificationType.COMMENT_ON_POST.value
    n.target_id = uuid.uuid4()
    n.target_type = "comment"
    n.post_id = uuid.uuid4()
    n.extra_data = None
    n.is_read = False
    n.created_at = datetime.now(timezone.utc)
    n.actor_username = "alice"
    return n


@pytest.fixture
def mock_db():
    return AsyncMock()
