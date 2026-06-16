"""Tests for Platform service routers."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.routers.v1 import router as v1_router
from src.core.dependencies import get_current_user
from src.database import get_db

USER_ID = uuid.uuid4()
COMMUNITY_ID = uuid.uuid4()
NOTIF_ID = uuid.uuid4()
NOW = datetime(2025, 1, 1, tzinfo=timezone.utc)


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(v1_router)
    app.dependency_overrides[get_db] = lambda: AsyncMock()
    app.dependency_overrides[get_current_user] = lambda: USER_ID
    return TestClient(app)


# ═══════════════════════════════════════════════════════════════
#  Notification routes
# ═══════════════════════════════════════════════════════════════

@patch("src.routers.v1.notification.NotificationService")
def test_list_notifications(MockSvc, client):
    instance = AsyncMock()
    instance.list_notifications.return_value = []
    MockSvc.return_value = instance
    resp = client.get("/v1/notifications/")
    assert resp.status_code == 200


@patch("src.routers.v1.notification.NotificationService")
def test_unread_count(MockSvc, client):
    instance = AsyncMock()
    instance.get_unread_count.return_value = MagicMock(count=3)
    MockSvc.return_value = instance
    resp = client.get("/v1/notifications/unread-count")
    assert resp.status_code == 200


@patch("src.routers.v1.notification.NotificationService")
def test_mark_all_read(MockSvc, client):
    instance = AsyncMock()
    MockSvc.return_value = instance
    resp = client.patch("/v1/notifications/read-all")
    assert resp.status_code == 204


@patch("src.routers.v1.notification.NotificationService")
def test_mark_read(MockSvc, client):
    instance = AsyncMock()
    instance.mark_as_read.return_value = MagicMock(
        id=NOTIF_ID, notification_type="COMMENT_ON_POST",
        actor_id=uuid.uuid4(), actor_username="actor",
        target_id=uuid.uuid4(), target_type="comment",
        post_id=uuid.uuid4(), extra_data=None,
        is_read=True, created_at=NOW,
    )
    MockSvc.return_value = instance
    resp = client.patch(f"/v1/notifications/{NOTIF_ID}/read")
    assert resp.status_code == 200


# ═══════════════════════════════════════════════════════════════
#  Search routes
# ═══════════════════════════════════════════════════════════════

@patch("src.routers.v1.search.SearchService")
def test_search_all(MockSvc, client):
    instance = AsyncMock()
    instance.search.return_value = MagicMock(
        posts=[], communities=[], comments=[], people=[],
    )
    MockSvc.return_value = instance
    resp = client.get("/v1/search/?q=test")
    assert resp.status_code == 200


@patch("src.routers.v1.search.SearchService")
def test_search_posts(MockSvc, client):
    instance = AsyncMock()
    instance.search.return_value = MagicMock(
        posts=[], communities=[], comments=[], people=[],
    )
    MockSvc.return_value = instance
    resp = client.get("/v1/search/?q=test&type=posts")
    assert resp.status_code == 200


# ═══════════════════════════════════════════════════════════════
#  Dashboard routes
# ═══════════════════════════════════════════════════════════════

@patch("src.routers.v1.dashboard.DashboardService")
def test_admin_dashboard(MockSvc, client):
    instance = AsyncMock()
    instance.get_admin_dashboard.return_value = MagicMock(
        total_users=100, new_users_this_week=10,
        total_communities=50, total_posts=200, total_comments=500,
    )
    MockSvc.return_value = instance
    resp = client.get("/v1/dashboard/admin")
    assert resp.status_code == 200


@patch("src.routers.v1.dashboard.DashboardService")
def test_moderator_dashboard(MockSvc, client):
    instance = AsyncMock()
    instance.get_moderator_dashboard.return_value = MagicMock(
        community_id=COMMUNITY_ID, member_count=10,
        post_count=20, comment_count=30,
        recent_posts=[], banned_users=[],
    )
    MockSvc.return_value = instance
    resp = client.get(f"/v1/dashboard/moderator/{COMMUNITY_ID}")
    assert resp.status_code == 200


@patch("src.routers.v1.dashboard.DashboardService")
def test_me_dashboard(MockSvc, client):
    instance = AsyncMock()
    instance.get_me_dashboard.return_value = MagicMock(
        user_id=USER_ID, username="testuser", karma=100,
        total_posts=10, total_comments=20, communities_joined=5,
    )
    MockSvc.return_value = instance
    resp = client.get("/v1/dashboard/me")
    assert resp.status_code == 200
