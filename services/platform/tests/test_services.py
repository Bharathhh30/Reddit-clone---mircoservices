"""Tests for Platform service business logic (search, notifications, dashboard)."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.enums import NotificationType
from src.schemas.search import SearchResponse
from src.schemas.notification import NotificationResponse, UnreadCountResponse
from src.schemas.dashboard import AdminDashboardResponse, ModeratorDashboardResponse, MeDashboardResponse
from src.services.search import SearchService
from src.services.notification import NotificationService
from src.services.dashboard import DashboardService


# ═══════════════════════════════════════════════════════════════
#  SearchService
# ═══════════════════════════════════════════════════════════════

def _search_service() -> SearchService:
    svc = SearchService(AsyncMock())
    svc.repo = AsyncMock()
    return svc


class TestSearchService:
    @pytest.mark.asyncio
    async def test_search_all(self):
        svc = _search_service()
        svc.repo.search_posts.return_value = []
        svc.repo.search_communities.return_value = []
        svc.repo.search_comments.return_value = []
        svc.repo.search_people.return_value = []

        result = await svc.search("python", "all", skip=0, limit=20)
        assert isinstance(result, SearchResponse)
        assert result.posts == []
        assert result.communities == []

    @pytest.mark.asyncio
    async def test_search_short_query(self):
        svc = _search_service()
        result = await svc.search("x", "all", skip=0, limit=20)
        assert isinstance(result, SearchResponse)
        assert result.posts == []

    @pytest.mark.asyncio
    async def test_search_posts_only(self):
        svc = _search_service()
        svc.repo.search_posts.return_value = []

        result = await svc.search("python", "posts", skip=0, limit=20)
        assert isinstance(result, SearchResponse)
        assert result.posts == []
        assert result.communities == []

    @pytest.mark.asyncio
    async def test_search_communities_only(self):
        svc = _search_service()
        svc.repo.search_communities.return_value = []

        result = await svc.search("python", "communities", skip=0, limit=20)
        assert isinstance(result, SearchResponse)

    @pytest.mark.asyncio
    async def test_search_people_only(self):
        svc = _search_service()
        svc.repo.search_people.return_value = []

        result = await svc.search("alice", "people", skip=0, limit=20)
        assert isinstance(result, SearchResponse)

    @pytest.mark.asyncio
    async def test_search_media_only(self):
        svc = _search_service()
        svc.repo.search_media.return_value = []

        result = await svc.search("cat", "media", skip=0, limit=20)
        assert isinstance(result, SearchResponse)


# ═══════════════════════════════════════════════════════════════
#  NotificationService
# ═══════════════════════════════════════════════════════════════

def _notification_service() -> NotificationService:
    svc = NotificationService(AsyncMock())
    svc.repo = AsyncMock()
    return svc


class TestNotificationServiceList:
    @pytest.mark.asyncio
    async def test_list_empty(self, user_id):
        svc = _notification_service()
        svc.repo.list_for_user.return_value = []

        result = await svc.list_notifications(user_id, skip=0, limit=20)
        assert result == []

    @pytest.mark.asyncio
    async def test_list_with_items(self, user_id, fake_notification):
        svc = _notification_service()
        # list_for_user returns dicts which get passed to NotificationResponse(**r)
        svc.repo.list_for_user.return_value = [{
            "id": fake_notification.id,
            "notification_type": fake_notification.notification_type,
            "actor_id": fake_notification.actor_id,
            "actor_username": fake_notification.actor_username,
            "target_id": fake_notification.target_id,
            "target_type": fake_notification.target_type,
            "post_id": fake_notification.post_id,
            "extra_data": fake_notification.extra_data,
            "is_read": fake_notification.is_read,
            "created_at": fake_notification.created_at,
        }]

        result = await svc.list_notifications(user_id, skip=0, limit=20)
        assert len(result) == 1
        assert isinstance(result[0], NotificationResponse)


class TestNotificationServiceUnread:
    @pytest.mark.asyncio
    async def test_unread_count(self, user_id):
        svc = _notification_service()
        svc.repo.get_unread_count.return_value = 3

        result = await svc.get_unread_count(user_id)
        assert isinstance(result, UnreadCountResponse)
        assert result.count == 3


class TestNotificationServiceMarkRead:
    @pytest.mark.asyncio
    async def test_mark_single(self, user_id, fake_notification):
        svc = _notification_service()
        svc.repo.mark_as_read.return_value = fake_notification

        result = await svc.mark_as_read(fake_notification.id, user_id)
        assert isinstance(result, NotificationResponse)
        svc.repo.mark_as_read.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_mark_single_not_found(self, user_id):
        svc = _notification_service()
        svc.repo.mark_as_read.return_value = None

        with pytest.raises(Exception, match="Notification not found"):
            await svc.mark_as_read(uuid.uuid4(), user_id)

    @pytest.mark.asyncio
    async def test_mark_all(self, user_id):
        svc = _notification_service()
        svc.repo.mark_all_as_read.return_value = None

        await svc.mark_all_as_read(user_id)
        svc.repo.mark_all_as_read.assert_awaited_once()


# ═══════════════════════════════════════════════════════════════
#  DashboardService
# ═══════════════════════════════════════════════════════════════

def _dashboard_service() -> DashboardService:
    svc = DashboardService(AsyncMock())
    svc.repo = AsyncMock()
    return svc


class TestDashboardServiceAdmin:
    @pytest.mark.asyncio
    async def test_admin_dashboard(self):
        svc = _dashboard_service()
        admin_user = MagicMock()
        admin_user.role = "ADMIN"
        svc.repo.get_user_search.return_value = admin_user
        svc.repo.count_users.return_value = 100
        svc.repo.count_new_users_since.return_value = 5
        svc.repo.count_communities.return_value = 10
        svc.repo.count_posts.return_value = 500
        svc.repo.count_comments.return_value = 2000

        result = await svc.get_admin_dashboard(uuid.uuid4())
        assert isinstance(result, AdminDashboardResponse)
        assert result.total_users == 100
        assert result.new_users_this_week == 5

    @pytest.mark.asyncio
    async def test_admin_dashboard_not_admin(self):
        svc = _dashboard_service()
        normal_user = MagicMock()
        normal_user.role = "USER"
        svc.repo.get_user_search.return_value = normal_user

        with pytest.raises(Exception, match="Admin access required"):
            await svc.get_admin_dashboard(uuid.uuid4())

    @pytest.mark.asyncio
    async def test_admin_dashboard_user_not_found(self):
        svc = _dashboard_service()
        svc.repo.get_user_search.return_value = None

        with pytest.raises(Exception, match="Admin access required"):
            await svc.get_admin_dashboard(uuid.uuid4())


class TestDashboardServiceMod:
    @pytest.mark.asyncio
    async def test_mod_dashboard(self, user_id):
        svc = _dashboard_service()
        cid = uuid.uuid4()
        mod_user = MagicMock()
        mod_user.role = "MODERATOR"
        svc.repo.get_user_search.return_value = mod_user
        svc.repo.get_community_search.return_value = MagicMock()

        stats = MagicMock()
        stats.member_count = 50
        stats.post_count = 100
        stats.comment_count = 300
        svc.repo.get_community_stats.return_value = stats
        svc.repo.get_recent_posts.return_value = []
        svc.repo.get_active_bans.return_value = []

        result = await svc.get_moderator_dashboard(cid, user_id)
        assert isinstance(result, ModeratorDashboardResponse)
        assert result.member_count == 50
        assert result.post_count == 100


class TestDashboardServiceMe:
    @pytest.mark.asyncio
    async def test_me_dashboard(self, user_id):
        svc = _dashboard_service()
        user = MagicMock()
        user.username = "alice"
        svc.repo.get_user_search.return_value = user

        stats = MagicMock()
        stats.karma = 42
        stats.post_count = 10
        stats.comment_count = 50
        stats.communities_joined = 3
        svc.repo.get_user_stats.return_value = stats

        result = await svc.get_me_dashboard(user_id)
        assert isinstance(result, MeDashboardResponse)
        assert result.username == "alice"
        assert result.karma == 42

    @pytest.mark.asyncio
    async def test_me_dashboard_not_found(self, user_id):
        svc = _dashboard_service()
        svc.repo.get_user_search.return_value = None

        with pytest.raises(Exception, match="User not found"):
            await svc.get_me_dashboard(user_id)
