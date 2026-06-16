"""Tests for Platform service Pydantic schemas."""
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.schemas.search import (
    PostSearchResult,
    CommunitySearchResult,
    CommentSearchResult,
    UserSearchResult,
    SearchResponse,
)
from src.schemas.notification import NotificationResponse, UnreadCountResponse
from src.schemas.dashboard import (
    AdminDashboardResponse,
    ModeratorDashboardResponse,
    MeDashboardResponse,
    BannedUserInfo,
)


# ── Search Schemas ───────────────────────────────────────────────

class TestPostSearchResult:
    def test_valid(self):
        now = datetime.now(timezone.utc)
        r = PostSearchResult(
            post_id=uuid.uuid4(), title="Title",
            body="Body", post_type="text",
            author_id=uuid.uuid4(),
            community_id=uuid.uuid4(),
            created_at=now,
        )
        assert r.title == "Title"

    def test_none_body(self):
        now = datetime.now(timezone.utc)
        r = PostSearchResult(
            post_id=uuid.uuid4(), title="T",
            body=None, post_type="image",
            author_id=uuid.uuid4(),
            community_id=uuid.uuid4(),
            created_at=now,
        )
        assert r.body is None


class TestCommunitySearchResult:
    def test_valid(self):
        r = CommunitySearchResult(
            community_id=uuid.uuid4(), name="Python",
            slug="python", description="A community",
            community_type="public",
            creator_id=uuid.uuid4(),
            created_at=datetime.now(timezone.utc),
        )
        assert r.slug == "python"


class TestCommentSearchResult:
    def test_valid(self):
        r = CommentSearchResult(
            comment_id=uuid.uuid4(), body="Nice",
            post_id=uuid.uuid4(), post_title="Post",
            author_id=uuid.uuid4(),
            community_id=uuid.uuid4(),
            created_at=datetime.now(timezone.utc),
        )
        assert r.body == "Nice"


class TestUserSearchResult:
    def test_valid(self):
        r = UserSearchResult(
            user_id=uuid.uuid4(), username="alice",
            name="Alice", avatar_url=None,
            about=None, karma=100,
            created_at=datetime.now(timezone.utc),
        )
        assert r.karma == 100

    def test_optional_fields(self):
        r = UserSearchResult(
            user_id=uuid.uuid4(), username="bob",
            name=None, avatar_url=None,
            about=None, karma=0,
            created_at=datetime.now(timezone.utc),
        )
        assert r.name is None


class TestSearchResponse:
    def test_empty(self):
        r = SearchResponse()
        assert r.posts == []
        assert r.communities == []
        assert r.comments == []
        assert r.people == []

    def test_with_results(self):
        now = datetime.now(timezone.utc)
        r = SearchResponse(
            posts=[PostSearchResult(
                post_id=uuid.uuid4(), title="T",
                body=None, post_type="text",
                author_id=uuid.uuid4(),
                community_id=uuid.uuid4(),
                created_at=now,
            )],
            people=[UserSearchResult(
                user_id=uuid.uuid4(), username="u",
                name="N", avatar_url=None,
                about=None, karma=0, created_at=now,
            )],
        )
        assert len(r.posts) == 1
        assert len(r.people) == 1


# ── Notification Schemas ─────────────────────────────────────────

class TestNotificationResponse:
    def test_valid(self):
        now = datetime.now(timezone.utc)
        r = NotificationResponse(
            id=uuid.uuid4(),
            notification_type="COMMENT_ON_POST",
            actor_id=uuid.uuid4(),
            actor_username="alice",
            target_id=uuid.uuid4(),
            target_type="comment",
            post_id=uuid.uuid4(),
            is_read=False,
            created_at=now,
        )
        assert r.notification_type == "COMMENT_ON_POST"
        assert not r.is_read

    def test_optional_fields(self):
        r = NotificationResponse(
            id=uuid.uuid4(),
            notification_type="ROLE_UPDATED",
            actor_id=uuid.uuid4(),
            target_id=None,
            target_type=None,
            is_read=True,
            created_at=datetime.now(timezone.utc),
        )
        assert r.actor_username is None
        assert r.extra_data is None

    def test_with_extra_data(self):
        r = NotificationResponse(
            id=uuid.uuid4(),
            notification_type="BANNED_FROM_COMMUNITY",
            actor_id=uuid.uuid4(),
            target_id=None,
            target_type=None,
            extra_data={"community_name": "test", "reason": "spam"},
            is_read=False,
            created_at=datetime.now(timezone.utc),
        )
        assert r.extra_data["reason"] == "spam"

    def test_mention_type(self):
        r = NotificationResponse(
            id=uuid.uuid4(),
            notification_type="MENTION_IN_COMMENT",
            actor_id=uuid.uuid4(),
            target_id=uuid.uuid4(),
            target_type="comment",
            post_id=uuid.uuid4(),
            is_read=False,
            created_at=datetime.now(timezone.utc),
        )
        assert r.notification_type == "MENTION_IN_COMMENT"


class TestUnreadCountResponse:
    def test_valid(self):
        r = UnreadCountResponse(count=5)
        assert r.count == 5

    def test_zero(self):
        r = UnreadCountResponse(count=0)
        assert r.count == 0


# ── Dashboard Schemas ────────────────────────────────────────────

class TestAdminDashboardResponse:
    def test_valid(self):
        r = AdminDashboardResponse(
            total_users=100, new_users_this_week=5,
            total_communities=10, total_posts=500,
            total_comments=2000,
        )
        assert r.total_users == 100

    def test_missing_field(self):
        with pytest.raises(ValidationError):
            AdminDashboardResponse(total_users=100)  # type: ignore[call-arg]


class TestModeratorDashboardResponse:
    def test_valid(self):
        now = datetime.now(timezone.utc)
        r = ModeratorDashboardResponse(
            community_id=uuid.uuid4(),
            member_count=50, post_count=100,
            comment_count=300,
            recent_posts=[],
            banned_users=[],
        )
        assert r.member_count == 50

    def test_with_banned_users(self):
        now = datetime.now(timezone.utc)
        ban = BannedUserInfo(
            user_id=uuid.uuid4(),
            username="baduser",
            banned_by=uuid.uuid4(),
            reason="Spam",
            banned_until=now,
        )
        r = ModeratorDashboardResponse(
            community_id=uuid.uuid4(),
            member_count=50, post_count=100,
            comment_count=300,
            recent_posts=[],
            banned_users=[ban],
        )
        assert len(r.banned_users) == 1
        assert r.banned_users[0].reason == "Spam"


class TestMeDashboardResponse:
    def test_valid(self):
        r = MeDashboardResponse(
            user_id=uuid.uuid4(),
            username="alice", karma=42,
            total_posts=10, total_comments=50,
            communities_joined=3,
        )
        assert r.karma == 42

    def test_missing_field(self):
        with pytest.raises(ValidationError):
            MeDashboardResponse(user_id=uuid.uuid4())  # type: ignore[call-arg]


class TestBannedUserInfo:
    def test_valid(self):
        info = BannedUserInfo(
            user_id=uuid.uuid4(),
            username="banned_user",
            banned_by=uuid.uuid4(),
            reason="Toxic behavior",
            banned_until=datetime.now(timezone.utc),
        )
        assert info.reason == "Toxic behavior"

    def test_null_reason(self):
        info = BannedUserInfo(
            user_id=uuid.uuid4(),
            banned_by=uuid.uuid4(),
            reason=None,
            banned_until=datetime.now(timezone.utc),
        )
        assert info.reason is None
