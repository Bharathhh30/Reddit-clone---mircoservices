"""Tests for Community service repositories."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.repositories.community import CommunityRepository
from src.repositories.community_member import CommunityMemberRepository
from src.repositories.community_ban import CommunityBanRepository
from src.core.enums import CommunityRole, MemberStatus
from src.schemas.community import CommunityCreate, CommunityUpdate


# ── CommunityRepository ─────────────────────────────────────────


class TestCommunityRepository:
    @pytest.mark.asyncio
    async def test_create(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        data = CommunityCreate(title="Test", community_type="public")
        result = await repo.create(data, uuid.uuid4(), "test-slug")
        db.add.assert_called_once()
        db.commit.assert_awaited_once()
        db.refresh.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_id(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.get_by_id(uuid.uuid4())
        assert result == fake

    @pytest.mark.asyncio
    async def test_get_by_slug(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.get_by_slug("test")
        assert result == fake

    @pytest.mark.asyncio
    async def test_get_all(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [MagicMock(), MagicMock()]
        db.execute.return_value = mock_result
        result = await repo.get_all()
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_update(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result

        data = CommunityUpdate(description="Updated")
        result = await repo.update(uuid.uuid4(), data)
        assert db.execute.await_count == 2  # update + get_by_id
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_found(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.delete(uuid.uuid4())
        assert result is True
        db.delete.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_not_found(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result
        result = await repo.delete(uuid.uuid4())
        assert result is False

    @pytest.mark.asyncio
    async def test_search(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [MagicMock()]
        db.execute.return_value = mock_result
        result = await repo.search("python", 0, 10)
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_get_private_community_ids(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [uuid.uuid4()]
        db.execute.return_value = mock_result
        result = await repo.get_private_community_ids()
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_update_health_score(self):
        db = AsyncMock()
        repo = CommunityRepository(db)
        await repo.update_health_score(uuid.uuid4(), 0.75)
        db.execute.assert_awaited_once()
        db.commit.assert_awaited_once()


# ── CommunityMemberRepository ───────────────────────────────────


class TestCommunityMemberRepository:
    @pytest.mark.asyncio
    async def test_add(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        result = await repo.add(uuid.uuid4(), uuid.uuid4(), CommunityRole.MEMBER, "john")
        db.add.assert_called_once()
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.get(uuid.uuid4(), uuid.uuid4())
        assert result == fake

    @pytest.mark.asyncio
    async def test_get_active(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.get_active(uuid.uuid4(), uuid.uuid4())
        assert result == fake

    @pytest.mark.asyncio
    async def test_get_all(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [MagicMock()]
        db.execute.return_value = mock_result
        result = await repo.get_all(uuid.uuid4())
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_get_pending(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [MagicMock()]
        db.execute.return_value = mock_result
        result = await repo.get_pending(uuid.uuid4())
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_update_status(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.update_status(uuid.uuid4(), uuid.uuid4(), MemberStatus.ACTIVE)
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_status_not_found(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result
        result = await repo.update_status(uuid.uuid4(), uuid.uuid4(), MemberStatus.ACTIVE)
        assert result is None

    @pytest.mark.asyncio
    async def test_update_role(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.update_role(uuid.uuid4(), uuid.uuid4(), CommunityRole.MODERATOR)
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_found(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.delete(uuid.uuid4(), uuid.uuid4())
        assert result is True
        db.delete.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_not_found(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        db.execute.return_value = mock_result
        result = await repo.delete(uuid.uuid4(), uuid.uuid4())
        assert result is False

    @pytest.mark.asyncio
    async def test_get_new_members_this_week_count(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        mock_result = MagicMock()
        mock_result.scalar.return_value = 5
        db.execute.return_value = mock_result
        result = await repo.get_new_members_this_week_count(uuid.uuid4())
        assert result == 5

    @pytest.mark.asyncio
    async def test_get_by_user(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [MagicMock(), MagicMock()]
        db.execute.return_value = mock_result
        result = await repo.get_by_user(uuid.uuid4())
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_update_avatar(self):
        db = AsyncMock()
        repo = CommunityMemberRepository(db)
        await repo.update_avatar(uuid.uuid4(), "https://img.com/a.png")
        db.execute.assert_awaited_once()
        db.commit.assert_awaited_once()


# ── CommunityBanRepository ──────────────────────────────────────


class TestCommunityBanRepository:
    @pytest.mark.asyncio
    async def test_create(self):
        db = AsyncMock()
        repo = CommunityBanRepository(db)
        result = await repo.create(
            uuid.uuid4(), uuid.uuid4(), uuid.uuid4(),
            datetime(2099, 1, 1, tzinfo=timezone.utc), "Spam", "john",
        )
        db.add.assert_called_once()
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_active_ban(self):
        db = AsyncMock()
        repo = CommunityBanRepository(db)
        fake = MagicMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.get_active_ban(uuid.uuid4(), uuid.uuid4())
        assert result == fake

    @pytest.mark.asyncio
    async def test_delete_found(self):
        db = AsyncMock()
        repo = CommunityBanRepository(db)
        fake = MagicMock()
        # First call: get_active_ban (returns scalars().first())
        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = fake
        db.execute.return_value = mock_result
        result = await repo.delete(uuid.uuid4(), uuid.uuid4())
        assert result is True
        db.commit.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_not_found(self):
        db = AsyncMock()
        repo = CommunityBanRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.first.return_value = None
        db.execute.return_value = mock_result
        result = await repo.delete(uuid.uuid4(), uuid.uuid4())
        assert result is False

    @pytest.mark.asyncio
    async def test_get_all_active_bans(self):
        db = AsyncMock()
        repo = CommunityBanRepository(db)
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [MagicMock()]
        db.execute.return_value = mock_result
        result = await repo.get_all_active_bans(uuid.uuid4())
        assert len(result) == 1

    @pytest.mark.asyncio
    async def test_get_ban_count(self):
        db = AsyncMock()
        repo = CommunityBanRepository(db)
        mock_result = MagicMock()
        mock_result.scalar.return_value = 3
        db.execute.return_value = mock_result
        result = await repo.get_ban_count(uuid.uuid4(), uuid.uuid4())
        assert result == 3
