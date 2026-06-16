"""Tests for Content service routers."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.routers.v1 import router as v1_router
from src.core.dependencies import (
    get_current_user, get_optional_current_user,
    get_post_service, get_comment_service, get_vote_service,
    AuthUser,
)
from src.core.enums import PostType, VoteType, VoteValue
from src.database import get_db

USER_ID = uuid.uuid4()
POST_ID = uuid.uuid4()
COMMENT_ID = uuid.uuid4()
COMMUNITY_ID = uuid.uuid4()
NOW = datetime(2025, 1, 1, tzinfo=timezone.utc)

auth_user = AuthUser(id=USER_ID, username="testuser", avatar_url="")


def _post_mock(**overrides):
    defaults = dict(
        id=POST_ID, title="Test Post", body="Hello", media_url=None,
        link_url=None, post_type=PostType.TEXT, community_id=COMMUNITY_ID,
        author_id=USER_ID, author_username="testuser", author_avatar_url=None,
        vote_score=5, comment_count=2, is_deleted=False, is_removed=False,
        user_vote=None, tags=[], created_at=NOW, updated_at=NOW,
    )
    defaults.update(overrides)
    return MagicMock(**defaults)


def _comment_mock(**overrides):
    defaults = dict(
        id=COMMENT_ID, content="Great!", post_id=POST_ID,
        author_id=USER_ID, author_username="testuser", author_avatar_url=None,
        parent_id=None, path=str(COMMENT_ID), depth=0, vote_score=1,
        is_deleted=False, is_edited=False, user_vote=None, created_at=NOW,
        replies=[],
    )
    defaults.update(overrides)
    return MagicMock(**defaults)


@pytest.fixture
def mock_post_svc():
    return AsyncMock()


@pytest.fixture
def mock_comment_svc():
    return AsyncMock()


@pytest.fixture
def mock_vote_svc():
    return AsyncMock()


@pytest.fixture
def client(mock_post_svc, mock_comment_svc, mock_vote_svc):
    app = FastAPI()
    app.include_router(v1_router)
    app.dependency_overrides[get_db] = lambda: AsyncMock()
    app.dependency_overrides[get_current_user] = lambda: auth_user
    app.dependency_overrides[get_optional_current_user] = lambda: auth_user
    app.dependency_overrides[get_post_service] = lambda: mock_post_svc
    app.dependency_overrides[get_comment_service] = lambda: mock_comment_svc
    app.dependency_overrides[get_vote_service] = lambda: mock_vote_svc
    return TestClient(app)


# ═══════════════════════════════════════════════════════════════
#  Post routes
# ═══════════════════════════════════════════════════════════════

def test_create_post(client, mock_post_svc):
    mock_post_svc.create_post.return_value = _post_mock()
    resp = client.post("/v1/posts/", json={
        "title": "Test Post", "body": "Hello",
        "community_id": str(COMMUNITY_ID),
    })
    assert resp.status_code == 201


def test_get_post(client, mock_post_svc):
    mock_post_svc.get_post.return_value = _post_mock()
    resp = client.get(f"/v1/posts/{POST_ID}")
    assert resp.status_code == 200


def test_update_post(client, mock_post_svc):
    mock_post_svc.update_post.return_value = _post_mock(title="Updated")
    resp = client.put(f"/v1/posts/{POST_ID}", json={"title": "Updated"})
    assert resp.status_code == 200


def test_delete_post(client, mock_post_svc):
    mock_post_svc.delete_post.return_value = None
    resp = client.delete(f"/v1/posts/{POST_ID}")
    assert resp.status_code == 204


def test_list_community_posts(client, mock_post_svc):
    mock_post_svc.list_community_posts.return_value = []
    resp = client.get(f"/v1/posts/community/{COMMUNITY_ID}")
    assert resp.status_code == 200


def test_list_community_posts_invalid_sort(client, mock_post_svc):
    mock_post_svc.list_community_posts.return_value = []
    resp = client.get(f"/v1/posts/community/{COMMUNITY_ID}?sort=invalid")
    assert resp.status_code == 200


def test_list_removed_posts(client, mock_post_svc):
    mock_post_svc.list_removed_posts.return_value = []
    resp = client.get(f"/v1/posts/community/{COMMUNITY_ID}/removed")
    assert resp.status_code == 200


def test_get_community_post_stats(client, mock_post_svc):
    mock_post_svc.get_community_stats.return_value = {"total": 10}
    resp = client.get(f"/v1/posts/community/{COMMUNITY_ID}/stats")
    assert resp.status_code == 200


def test_list_user_posts(client, mock_post_svc):
    mock_post_svc.list_user_posts.return_value = []
    resp = client.get(f"/v1/posts/user/{USER_ID}")
    assert resp.status_code == 200


def test_remove_post(client, mock_post_svc):
    mock_post_svc.remove_post.return_value = _post_mock(is_removed=True)
    resp = client.post(f"/v1/posts/{POST_ID}/remove")
    assert resp.status_code == 200


def test_restore_post(client, mock_post_svc):
    mock_post_svc.restore_post.return_value = _post_mock()
    resp = client.post(f"/v1/posts/{POST_ID}/restore")
    assert resp.status_code == 200


def test_list_posts_by_tag(client, mock_post_svc):
    mock_post_svc.list_posts_by_tag.return_value = []
    resp = client.get("/v1/posts/tag/python")
    assert resp.status_code == 200


@patch("src.routers.v1.post.PostService.get_community_recent_tags", new_callable=AsyncMock, return_value=["python"])
def test_get_community_recent_tags(mock_tags, client):
    resp = client.get(f"/v1/posts/community/{COMMUNITY_ID}/recent-tags")
    assert resp.status_code == 200


# ═══════════════════════════════════════════════════════════════
#  Comment routes
# ═══════════════════════════════════════════════════════════════

def test_create_comment(client, mock_comment_svc):
    mock_comment_svc.create_comment.return_value = _comment_mock()
    resp = client.post("/v1/comments/", json={
        "content": "Great!", "post_id": str(POST_ID),
    })
    assert resp.status_code == 201


def test_get_post_comments(client, mock_comment_svc):
    mock_comment_svc.get_post_comments.return_value = []
    resp = client.get(f"/v1/comments/post/{POST_ID}")
    assert resp.status_code == 200


def test_list_user_comments(client, mock_comment_svc):
    mock_comment_svc.list_user_comments.return_value = []
    resp = client.get(f"/v1/comments/user/{USER_ID}")
    assert resp.status_code == 200


def test_update_comment(client, mock_comment_svc):
    mock_comment_svc.update_comment.return_value = _comment_mock(content="Edited", is_edited=True)
    resp = client.put(f"/v1/comments/{COMMENT_ID}", json={"content": "Edited"})
    assert resp.status_code == 200


def test_delete_comment(client, mock_comment_svc):
    mock_comment_svc.delete_comment.return_value = None
    resp = client.delete(f"/v1/comments/{COMMENT_ID}")
    assert resp.status_code == 204


# ═══════════════════════════════════════════════════════════════
#  Vote routes
# ═══════════════════════════════════════════════════════════════

def test_cast_vote(client, mock_vote_svc):
    mock_vote_svc.cast_vote.return_value = MagicMock(
        action="created", vote_score=6, vote=None,
    )
    resp = client.post("/v1/votes/", json={
        "target_id": str(POST_ID), "target_type": "post", "value": 1,
    })
    assert resp.status_code == 200


# ═══════════════════════════════════════════════════════════════
#  Feed routes
# ═══════════════════════════════════════════════════════════════

@patch("src.routers.v1.feed.get_private_community_ids", new_callable=AsyncMock, return_value=[])
@patch("src.routers.v1.feed.get_user_community_ids", new_callable=AsyncMock, return_value=[])
def test_feed_default(mock_ids, mock_private, client, mock_post_svc):
    mock_post_svc.repo.list_feed.return_value = []
    resp = client.get("/v1/feed/")
    assert resp.status_code == 200


@patch("src.routers.v1.feed.get_private_community_ids", new_callable=AsyncMock, return_value=[])
@patch("src.routers.v1.feed.get_user_community_ids", new_callable=AsyncMock, return_value=[COMMUNITY_ID])
def test_feed_joined(mock_ids, mock_private, client, mock_post_svc):
    mock_post_svc.repo.list_feed.return_value = []
    resp = client.get("/v1/feed/?filter=joined")
    assert resp.status_code == 200


@patch("src.routers.v1.feed.get_private_community_ids", new_callable=AsyncMock, return_value=[COMMUNITY_ID])
@patch("src.routers.v1.feed.get_user_community_ids", new_callable=AsyncMock, return_value=[])
def test_feed_filters_private(mock_ids, mock_private, client, mock_post_svc):
    post = _post_mock(community_id=COMMUNITY_ID)
    mock_post_svc.repo.list_feed.return_value = [post]
    resp = client.get("/v1/feed/")
    assert resp.status_code == 200


@patch("src.routers.v1.feed.get_private_community_ids", new_callable=AsyncMock, return_value=[])
@patch("src.routers.v1.feed.get_user_community_ids", new_callable=AsyncMock, return_value=[])
def test_feed_invalid_sort(mock_ids, mock_private, client, mock_post_svc):
    mock_post_svc.repo.list_feed.return_value = []
    resp = client.get("/v1/feed/?sort=badvalue")
    assert resp.status_code == 200
