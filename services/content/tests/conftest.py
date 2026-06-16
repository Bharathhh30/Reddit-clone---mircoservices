import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.core.enums import PostType, VoteType, VoteValue


@pytest.fixture
def author_id():
    return uuid.uuid4()


@pytest.fixture
def community_id():
    return uuid.uuid4()


@pytest.fixture
def fake_post(author_id, community_id):
    p = MagicMock()
    p.id = uuid.uuid4()
    p.title = "Test Post"
    p.body = "Hello world"
    p.media_url = None
    p.link_url = None
    p.post_type = PostType.TEXT
    p.community_id = community_id
    p.author_id = author_id
    p.author_username = "poster"
    p.author_avatar_url = None
    p.vote_score = 5
    p.comment_count = 2
    p.is_deleted = False
    p.is_removed = False
    p.removed_by = None
    p.tags = []
    p.created_at = datetime.now(timezone.utc)
    p.updated_at = datetime.now(timezone.utc)
    return p


@pytest.fixture
def fake_comment(author_id):
    c = MagicMock()
    c.id = uuid.uuid4()
    c.content = "Great post!"
    c.post_id = uuid.uuid4()
    c.author_id = author_id
    c.author_username = "commenter"
    c.author_avatar_url = None
    c.parent_id = None
    c.path = str(c.id)
    c.depth = 0
    c.vote_score = 1
    c.is_deleted = False
    c.is_edited = False
    c.created_at = datetime.now(timezone.utc)
    return c


@pytest.fixture
def fake_vote(author_id):
    v = MagicMock()
    v.id = uuid.uuid4()
    v.user_id = author_id
    v.target_id = uuid.uuid4()
    v.target_type = VoteType.POST
    v.value = VoteValue.UPVOTE
    v.created_at = datetime.now(timezone.utc)
    return v


@pytest.fixture
def mock_db():
    return AsyncMock()
