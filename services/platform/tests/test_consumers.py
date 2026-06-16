"""Tests for Platform service consumers."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _mock_db():
    """Create a mock async session with context manager support."""
    db = AsyncMock()
    return db


def _session_cm(db):
    """Create a SessionLocal mock that returns db as async context manager."""
    cm = AsyncMock()
    cm.__aenter__.return_value = db
    cm.__aexit__.return_value = False
    return cm


def _scalar_result(value):
    r = MagicMock()
    r.scalar_one_or_none.return_value = value
    return r


# ═══════════════════════════════════════════════════════════════
#  User consumer
# ═══════════════════════════════════════════════════════════════

class TestUserConsumer:
    @pytest.mark.asyncio
    @patch("src.consumers.user_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.user_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.user_consumer.SessionLocal")
    async def test_handle_user_created(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        # First execute: check UserSearch exists → None (new)
        # Second execute: check UserStats exists → None (new)
        db.execute = AsyncMock(side_effect=[_scalar_result(None), _scalar_result(None)])

        from src.consumers.user_consumer import _handle_user_created
        await _handle_user_created({
            "event_id": "e1", "user_id": str(uuid.uuid4()),
            "username": "newuser", "created_at": "2025-01-01T00:00:00",
        })
        assert db.add.call_count == 2  # UserSearch + UserStats
        mock_mark.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.user_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_user_created_idempotent(self, mock_is):
        from src.consumers.user_consumer import _handle_user_created
        await _handle_user_created({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.user_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.user_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.user_consumer.SessionLocal")
    async def test_handle_user_updated(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)

        from src.consumers.user_consumer import _handle_user_updated
        await _handle_user_updated({
            "event_id": "e2", "user_id": str(uuid.uuid4()),
            "username": "updated",
        })
        db.execute.assert_awaited_once()
        mock_mark.assert_awaited_once()


# ═══════════════════════════════════════════════════════════════
#  Community consumer
# ═══════════════════════════════════════════════════════════════

class TestCommunityConsumer:
    @pytest.mark.asyncio
    @patch("src.consumers.community_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.community_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.community_consumer.SessionLocal")
    async def test_handle_community_created(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        # Check CommunitySearch, CommunityStats, UserStats
        us = MagicMock(communities_joined=0)
        db.execute = AsyncMock(side_effect=[_scalar_result(None), _scalar_result(None), _scalar_result(us)])

        from src.consumers.community_consumer import _handle_community_created
        await _handle_community_created({
            "event_id": "e1", "community_id": str(uuid.uuid4()),
            "creator_id": str(uuid.uuid4()), "name": "Test",
            "slug": "test", "created_at": "2025-01-01T00:00:00",
        })
        mock_mark.assert_awaited_once()
        assert us.communities_joined == 1

    @pytest.mark.asyncio
    @patch("src.consumers.community_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_community_created_idempotent(self, mock_is):
        from src.consumers.community_consumer import _handle_community_created
        await _handle_community_created({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.community_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.community_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.community_consumer.SessionLocal")
    async def test_handle_community_updated(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)

        from src.consumers.community_consumer import _handle_community_updated
        await _handle_community_updated({
            "event_id": "e2", "community_id": str(uuid.uuid4()),
            "name": "Updated", "slug": "updated",
        })
        mock_mark.assert_awaited_once()


# ═══════════════════════════════════════════════════════════════
#  Post consumer
# ═══════════════════════════════════════════════════════════════

class TestPostConsumer:
    @pytest.mark.asyncio
    @patch("src.consumers.post_consumer.manager")
    @patch("src.consumers.post_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.post_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.post_consumer.SessionLocal")
    async def test_handle_post_created(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()
        # PostSearch check, CommunityStats, UserStats
        db.execute = AsyncMock(side_effect=[
            _scalar_result(None),  # no existing post
            _scalar_result(MagicMock(post_count=5)),  # community stats
            _scalar_result(MagicMock(post_count=2)),  # user stats
        ])

        from src.consumers.post_consumer import _handle_post_created
        await _handle_post_created({
            "event_id": "e1", "post_id": str(uuid.uuid4()),
            "title": "T", "author_id": str(uuid.uuid4()),
            "community_id": str(uuid.uuid4()),
            "created_at": "2025-01-01T00:00:00",
        })
        mock_mark.assert_awaited_once()
        assert mock_mgr.broadcast.await_count == 2  # feed + community

    @pytest.mark.asyncio
    @patch("src.consumers.post_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_post_created_idempotent(self, mock_is):
        from src.consumers.post_consumer import _handle_post_created
        await _handle_post_created({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.post_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.post_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.post_consumer.SessionLocal")
    async def test_handle_post_updated(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)

        from src.consumers.post_consumer import _handle_post_updated
        await _handle_post_updated({
            "event_id": "e2", "post_id": str(uuid.uuid4()),
            "title": "Updated",
        })
        mock_mark.assert_awaited_once()


# ═══════════════════════════════════════════════════════════════
#  Comment consumer
# ═══════════════════════════════════════════════════════════════

class TestCommentConsumer:
    @pytest.mark.asyncio
    @patch("src.consumers.comment_consumer.manager")
    @patch("src.consumers.comment_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.comment_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.comment_consumer.SessionLocal")
    async def test_handle_comment_created_basic(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()
        mock_mgr._rooms = {}

        author_id = uuid.uuid4()
        post_author_id = uuid.uuid4()

        # Execute calls: CommentSearch check, CommunityStats, UserStats, author username, post_author notif, commenters
        all_commenters = MagicMock()
        all_commenters.scalars.return_value.all.return_value = []

        db.execute = AsyncMock(side_effect=[
            _scalar_result(None),  # comment not exists
            _scalar_result(MagicMock(comment_count=0)),  # community stats
            _scalar_result(MagicMock(comment_count=0)),  # user stats
            _scalar_result("commenter"),  # author username
            all_commenters,  # all commenters on post
        ])

        from src.consumers.comment_consumer import _handle_comment_created
        await _handle_comment_created({
            "event_id": "e1", "comment_id": str(uuid.uuid4()),
            "body": "Hello", "post_id": str(uuid.uuid4()),
            "post_title": "Test Post",
            "author_id": str(author_id),
            "post_author_id": str(post_author_id),
            "community_id": str(uuid.uuid4()),
            "created_at": "2025-01-01T00:00:00",
        })
        mock_mark.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.comment_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_comment_created_idempotent(self, mock_is):
        from src.consumers.comment_consumer import _handle_comment_created
        await _handle_comment_created({"event_id": "e1"})


# ═══════════════════════════════════════════════════════════════
#  Vote consumer
# ═══════════════════════════════════════════════════════════════

class TestVoteConsumer:
    @pytest.mark.asyncio
    @patch("src.consumers.vote_consumer.manager")
    @patch("src.consumers.vote_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.vote_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.vote_consumer.SessionLocal")
    async def test_handle_vote_cast_post(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        post_id = uuid.uuid4()
        community_id = uuid.uuid4()

        us = MagicMock(karma=10)
        ps = MagicMock(community_id=community_id)
        db.execute = AsyncMock(side_effect=[
            _scalar_result(us),  # UserStats
            _scalar_result(ps),  # PostSearch
        ])

        from src.consumers.vote_consumer import _handle_vote_cast
        await _handle_vote_cast({
            "event_id": "e1", "action": "created",
            "target_id": str(post_id), "target_type": "post",
            "voter_id": str(uuid.uuid4()),
            "target_author_id": str(uuid.uuid4()),
            "value": 1,
        })
        mock_mark.assert_awaited_once()
        assert us.karma == 11

    @pytest.mark.asyncio
    @patch("src.consumers.vote_consumer.manager")
    @patch("src.consumers.vote_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.vote_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.vote_consumer.SessionLocal")
    async def test_handle_vote_cast_comment(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        us = MagicMock(karma=10)
        cs = MagicMock(post_id=uuid.uuid4(), community_id=uuid.uuid4())
        db.execute = AsyncMock(side_effect=[
            _scalar_result(us),  # UserStats
            _scalar_result(cs),  # CommentSearch
        ])

        from src.consumers.vote_consumer import _handle_vote_cast
        await _handle_vote_cast({
            "event_id": "e2", "action": "removed",
            "target_id": str(uuid.uuid4()), "target_type": "comment",
            "voter_id": str(uuid.uuid4()),
            "target_author_id": str(uuid.uuid4()),
            "value": -1,
        })
        mock_mark.assert_awaited_once()
        # action removed + value -1: karma -= value → 10 - (-1) = 11
        assert us.karma == 11

    @pytest.mark.asyncio
    @patch("src.consumers.vote_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_vote_cast_idempotent(self, mock_is):
        from src.consumers.vote_consumer import _handle_vote_cast
        await _handle_vote_cast({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.vote_consumer.manager")
    @patch("src.consumers.vote_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.vote_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.vote_consumer.SessionLocal")
    async def test_handle_vote_cast_flipped(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        us = MagicMock(karma=10)
        ps = MagicMock(community_id=uuid.uuid4())
        db.execute = AsyncMock(side_effect=[
            _scalar_result(us),
            _scalar_result(ps),
        ])

        from src.consumers.vote_consumer import _handle_vote_cast
        await _handle_vote_cast({
            "event_id": "e3", "action": "flipped",
            "target_id": str(uuid.uuid4()), "target_type": "post",
            "voter_id": str(uuid.uuid4()),
            "target_author_id": str(uuid.uuid4()),
            "value": 1,
        })
        assert us.karma == 12  # flipped: karma += 2 * value


# ═══════════════════════════════════════════════════════════════
#  Ban consumer
# ═══════════════════════════════════════════════════════════════

class TestBanConsumer:
    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.manager")
    @patch("src.consumers.ban_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.ban_consumer.SessionLocal")
    async def test_handle_member_banned(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        from src.consumers.ban_consumer import _handle_member_banned
        await _handle_member_banned({
            "event_id": "e1",
            "community_id": str(uuid.uuid4()),
            "user_id": str(uuid.uuid4()),
            "community_name": "TestComm",
            "banned_by": str(uuid.uuid4()),
            "reason": "spam",
            "banned_until": "2025-12-31T00:00:00",
        })
        mock_mark.assert_awaited_once()
        mock_mgr.broadcast.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.manager")
    @patch("src.consumers.ban_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.ban_consumer.SessionLocal")
    async def test_handle_member_unbanned(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        from src.consumers.ban_consumer import _handle_member_unbanned
        await _handle_member_unbanned({
            "event_id": "e2",
            "community_id": str(uuid.uuid4()),
            "user_id": str(uuid.uuid4()),
            "community_name": "TestComm",
            "unbanned_by": str(uuid.uuid4()),
        })
        mock_mark.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.ban_consumer.SessionLocal")
    async def test_handle_member_joined(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        cs = MagicMock(member_count=5)
        us = MagicMock(communities_joined=2)
        db.execute = AsyncMock(side_effect=[_scalar_result(cs), _scalar_result(us)])

        from src.consumers.ban_consumer import _handle_member_joined
        await _handle_member_joined({
            "event_id": "e3",
            "community_id": str(uuid.uuid4()),
            "user_id": str(uuid.uuid4()),
        })
        assert cs.member_count == 6
        assert us.communities_joined == 3

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.ban_consumer.SessionLocal")
    async def test_handle_member_joined_new_stats(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        db.execute = AsyncMock(side_effect=[_scalar_result(None), _scalar_result(None)])

        from src.consumers.ban_consumer import _handle_member_joined
        await _handle_member_joined({
            "event_id": "e3b",
            "community_id": str(uuid.uuid4()),
            "user_id": str(uuid.uuid4()),
        })
        assert db.add.call_count == 2

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.ban_consumer.SessionLocal")
    async def test_handle_member_left(self, mock_sl, mock_is, mock_mark):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        cs = MagicMock(member_count=5)
        us = MagicMock(communities_joined=3)
        db.execute = AsyncMock(side_effect=[_scalar_result(cs), _scalar_result(us)])

        from src.consumers.ban_consumer import _handle_member_left
        await _handle_member_left({
            "event_id": "e4",
            "community_id": str(uuid.uuid4()),
            "user_id": str(uuid.uuid4()),
        })
        assert cs.member_count == 4
        assert us.communities_joined == 2

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.manager")
    @patch("src.consumers.ban_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.ban_consumer.SessionLocal")
    async def test_handle_member_removed(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        from src.consumers.ban_consumer import _handle_member_removed
        await _handle_member_removed({
            "event_id": "e5",
            "user_id": str(uuid.uuid4()),
            "community_id": str(uuid.uuid4()),
            "community_name": "TestComm",
            "removed_by": str(uuid.uuid4()),
            "reason": "violation",
        })
        mock_mark.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_member_banned_idempotent(self, mock_is):
        from src.consumers.ban_consumer import _handle_member_banned
        await _handle_member_banned({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_member_left_idempotent(self, mock_is):
        from src.consumers.ban_consumer import _handle_member_left
        await _handle_member_left({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.ban_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_member_removed_idempotent(self, mock_is):
        from src.consumers.ban_consumer import _handle_member_removed
        await _handle_member_removed({"event_id": "e1"})


# ═══════════════════════════════════════════════════════════════
#  Membership consumer
# ═══════════════════════════════════════════════════════════════

class TestMembershipConsumer:
    @pytest.mark.asyncio
    @patch("src.consumers.membership_consumer.manager")
    @patch("src.consumers.membership_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.membership_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.membership_consumer.SessionLocal")
    async def test_handle_join_requested(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        from src.consumers.membership_consumer import _handle_join_requested
        await _handle_join_requested({
            "event_id": "e1",
            "community_id": str(uuid.uuid4()),
            "community_name": "TestComm",
            "user_id": str(uuid.uuid4()),
            "username": "requester",
            "creator_id": str(uuid.uuid4()),
        })
        mock_mark.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.membership_consumer.manager")
    @patch("src.consumers.membership_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.membership_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.membership_consumer.SessionLocal")
    async def test_handle_join_approved(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        from src.consumers.membership_consumer import _handle_join_approved
        await _handle_join_approved({
            "event_id": "e2",
            "community_id": str(uuid.uuid4()),
            "community_name": "TestComm",
            "user_id": str(uuid.uuid4()),
        })
        mock_mark.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.membership_consumer.manager")
    @patch("src.consumers.membership_consumer.mark_processed", new_callable=AsyncMock)
    @patch("src.consumers.membership_consumer.is_processed", new_callable=AsyncMock, return_value=False)
    @patch("src.consumers.membership_consumer.SessionLocal")
    async def test_handle_role_updated(self, mock_sl, mock_is, mock_mark, mock_mgr):
        db = _mock_db()
        mock_sl.return_value = _session_cm(db)
        mock_mgr.broadcast = AsyncMock()

        from src.consumers.membership_consumer import _handle_role_updated
        await _handle_role_updated({
            "event_id": "e3",
            "community_id": str(uuid.uuid4()),
            "community_name": "TestComm",
            "user_id": str(uuid.uuid4()),
            "old_role": "member",
            "new_role": "moderator",
            "actor_id": str(uuid.uuid4()),
            "actor_username": "admin",
        })
        mock_mark.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.consumers.membership_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_join_requested_idempotent(self, mock_is):
        from src.consumers.membership_consumer import _handle_join_requested
        await _handle_join_requested({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.membership_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_join_approved_idempotent(self, mock_is):
        from src.consumers.membership_consumer import _handle_join_approved
        await _handle_join_approved({"event_id": "e1"})

    @pytest.mark.asyncio
    @patch("src.consumers.membership_consumer.is_processed", new_callable=AsyncMock, return_value=True)
    async def test_handle_role_updated_idempotent(self, mock_is):
        from src.consumers.membership_consumer import _handle_role_updated
        await _handle_role_updated({"event_id": "e1"})
