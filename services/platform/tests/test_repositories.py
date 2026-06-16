"""Tests for Platform service repositories."""
import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.repositories.notification import NotificationRepository
from src.repositories.search import SearchRepository
from src.repositories.dashboard import DashboardRepository


# ═══════════════════════════════════════════════════════════════
#  NotificationRepository
# ═══════════════════════════════════════════════════════════════

class TestNotificationRepository:
    @pytest.fixture
    def repo(self):
        return NotificationRepository(AsyncMock())

    @pytest.mark.asyncio
    async def test_list_for_user(self, repo):
        notif = MagicMock(
            id=uuid.uuid4(), notification_type="COMMENT_ON_POST",
            actor_id=uuid.uuid4(), target_id=uuid.uuid4(), target_type="comment",
            post_id=uuid.uuid4(), extra_data=None, is_read=False,
            created_at=MagicMock(),
        )
        mock_result = MagicMock()
        mock_result.all.return_value = [(notif, "actor_user")]
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_for_user(uuid.uuid4(), 0, 20)
        assert len(result) == 1
        assert result[0]["actor_username"] == "actor_user"

    @pytest.mark.asyncio
    async def test_get_unread_count(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 5
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_unread_count(uuid.uuid4())
        assert result == 5

    @pytest.mark.asyncio
    async def test_get_by_id(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_by_id(uuid.uuid4())
        assert result is not None

    @pytest.mark.asyncio
    async def test_mark_as_read_found(self, repo):
        uid = uuid.uuid4()
        notif = MagicMock(recipient_id=uid, is_read=False)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = notif
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.commit = AsyncMock()
        result = await repo.mark_as_read(uuid.uuid4(), uid)
        assert result is not None
        assert notif.is_read is True

    @pytest.mark.asyncio
    async def test_mark_as_read_not_found(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.mark_as_read(uuid.uuid4(), uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_mark_as_read_wrong_user(self, repo):
        notif = MagicMock(recipient_id=uuid.uuid4())
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = notif
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.mark_as_read(uuid.uuid4(), uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_mark_all_as_read(self, repo):
        repo.db.execute = AsyncMock()
        repo.db.commit = AsyncMock()
        await repo.mark_all_as_read(uuid.uuid4())
        repo.db.execute.assert_awaited_once()
        repo.db.commit.assert_awaited_once()


# ═══════════════════════════════════════════════════════════════
#  SearchRepository
# ═══════════════════════════════════════════════════════════════

class TestSearchRepository:
    @pytest.fixture
    def repo(self):
        return SearchRepository(AsyncMock())

    def _mock_scalars(self, repo, items=None):
        scalars = MagicMock()
        scalars.all.return_value = items or []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)

    @pytest.mark.asyncio
    async def test_search_posts(self, repo):
        self._mock_scalars(repo)
        result = await repo.search_posts("test", 0, 20)
        assert result == []

    @pytest.mark.asyncio
    async def test_search_media(self, repo):
        self._mock_scalars(repo)
        result = await repo.search_media("test", 0, 20)
        assert result == []

    @pytest.mark.asyncio
    async def test_search_communities(self, repo):
        self._mock_scalars(repo)
        result = await repo.search_communities("test", 0, 20)
        assert result == []

    @pytest.mark.asyncio
    async def test_search_comments(self, repo):
        self._mock_scalars(repo)
        result = await repo.search_comments("test", 0, 20)
        assert result == []

    @pytest.mark.asyncio
    async def test_search_people(self, repo):
        self._mock_scalars(repo)
        result = await repo.search_people("test", 0, 20)
        assert result == []


# ═══════════════════════════════════════════════════════════════
#  DashboardRepository
# ═══════════════════════════════════════════════════════════════

class TestDashboardRepository:
    @pytest.fixture
    def repo(self):
        return DashboardRepository(AsyncMock())

    @pytest.mark.asyncio
    async def test_count_users(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 100
        repo.db.execute = AsyncMock(return_value=mock_result)
        assert await repo.count_users() == 100

    @pytest.mark.asyncio
    async def test_count_new_users_since(self, repo):
        from datetime import datetime
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 10
        repo.db.execute = AsyncMock(return_value=mock_result)
        assert await repo.count_new_users_since(datetime.now()) == 10

    @pytest.mark.asyncio
    async def test_count_communities(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 50
        repo.db.execute = AsyncMock(return_value=mock_result)
        assert await repo.count_communities() == 50

    @pytest.mark.asyncio
    async def test_count_posts(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 200
        repo.db.execute = AsyncMock(return_value=mock_result)
        assert await repo.count_posts() == 200

    @pytest.mark.asyncio
    async def test_count_comments(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one.return_value = 500
        repo.db.execute = AsyncMock(return_value=mock_result)
        assert await repo.count_comments() == 500

    @pytest.mark.asyncio
    async def test_get_community_stats(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_community_stats(uuid.uuid4())
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_community_search(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_community_search(uuid.uuid4())
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_recent_posts(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_recent_posts(uuid.uuid4())
        assert result == []

    @pytest.mark.asyncio
    async def test_get_user_search(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_user_search(uuid.uuid4())
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_user_stats(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_user_stats(uuid.uuid4())
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_active_bans(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_active_bans(uuid.uuid4())
        assert result == []
