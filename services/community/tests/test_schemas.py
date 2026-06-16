"""Tests for Community service Pydantic schemas."""
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.core.enums import CommunityType, CommunityRole, MemberStatus
from src.schemas.community import (
    CommunityCreate,
    CommunityUpdate,
    CommunityResponse,
    CommunityMemberResponse,
    UpdateMemberRoleRequest,
    BanMemberRequest,
    RemoveMemberRequest,
    BanResponse,
    BanStatusResponse,
    RemoveMemberResponse,
    MessageResponse,
)


# ── CommunityCreate ─────────────────────────────────────────────

class TestCommunityCreate:
    def test_valid_public(self):
        c = CommunityCreate(
            title="Python Devs",
            community_type=CommunityType.PUBLIC,
        )
        assert c.title == "Python Devs"
        assert c.community_type == CommunityType.PUBLIC
        assert c.description is None
        assert c.karma_threshold == 0

    def test_valid_private_with_all_fields(self):
        c = CommunityCreate(
            title="Secret Club",
            description="Invite only",
            rules="Rule 1: no spam",
            avatar_url="https://img.com/a.png",
            community_type=CommunityType.PRIVATE,
            karma_threshold=100,
        )
        assert c.community_type == CommunityType.PRIVATE
        assert c.karma_threshold == 100

    def test_missing_required(self):
        with pytest.raises(ValidationError):
            CommunityCreate(description="no title")  # type: ignore[call-arg]

    def test_invalid_type(self):
        with pytest.raises(ValidationError):
            CommunityCreate(title="X", community_type="secret")  # type: ignore[arg-type]


# ── CommunityUpdate ─────────────────────────────────────────────

class TestCommunityUpdate:
    def test_partial_update(self):
        u = CommunityUpdate(title="New Title")
        assert u.title == "New Title"
        assert u.description is None
        assert u.community_type is None

    def test_empty_is_valid(self):
        u = CommunityUpdate()
        assert u.title is None

    def test_type_change(self):
        u = CommunityUpdate(community_type=CommunityType.PRIVATE)
        assert u.community_type == CommunityType.PRIVATE


# ── CommunityResponse ───────────────────────────────────────────

class TestCommunityResponse:
    def test_valid(self):
        uid = uuid.uuid4()
        resp = CommunityResponse(
            id=uuid.uuid4(), title="Test", slug="test",
            creator_id=uid, community_type=CommunityType.PUBLIC,
            member_count=10, post_count=5, is_active=True,
            created_at=datetime.now(timezone.utc),
        )
        assert resp.member_count == 10
        assert resp.health_score is None

    def test_from_attributes(self, fake_community):
        resp = CommunityResponse.model_validate(fake_community)
        assert resp.title == "Test Community"


# ── CommunityMemberResponse ─────────────────────────────────────

class TestCommunityMemberResponse:
    def test_valid(self):
        resp = CommunityMemberResponse(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            community_id=uuid.uuid4(),
            role=CommunityRole.MEMBER,
            status=MemberStatus.ACTIVE,
            joined_at=datetime.now(timezone.utc),
        )
        assert resp.role == CommunityRole.MEMBER

    def test_pending_status(self):
        resp = CommunityMemberResponse(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            community_id=uuid.uuid4(),
            role=CommunityRole.MEMBER,
            status=MemberStatus.PENDING,
            joined_at=datetime.now(timezone.utc),
        )
        assert resp.status == MemberStatus.PENDING

    def test_from_attributes(self, fake_member):
        resp = CommunityMemberResponse.model_validate(fake_member)
        assert resp.role == CommunityRole.CREATOR


# ── UpdateMemberRoleRequest ──────────────────────────────────────

class TestUpdateMemberRoleRequest:
    def test_valid(self):
        req = UpdateMemberRoleRequest(role=CommunityRole.MODERATOR)
        assert req.role == CommunityRole.MODERATOR

    def test_invalid_role(self):
        with pytest.raises(ValidationError):
            UpdateMemberRoleRequest(role="superadmin")  # type: ignore[arg-type]


# ── BanMemberRequest ─────────────────────────────────────────────

class TestBanMemberRequest:
    def test_with_reason(self):
        req = BanMemberRequest(reason="Spamming")
        assert req.reason == "Spamming"

    def test_without_reason(self):
        req = BanMemberRequest()
        assert req.reason is None


# ── RemoveMemberRequest ─────────────────────────────────────────

class TestRemoveMemberRequest:
    def test_with_reason(self):
        req = RemoveMemberRequest(reason="Inactive")
        assert req.reason == "Inactive"


# ── BanResponse ──────────────────────────────────────────────────

class TestBanResponse:
    def test_valid(self):
        now = datetime.now(timezone.utc)
        resp = BanResponse(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            community_id=uuid.uuid4(),
            banned_by=uuid.uuid4(),
            banned_until=now,
            created_at=now,
        )
        assert resp.reason is None
        assert resp.revoked_at is None


# ── BanStatusResponse ───────────────────────────────────────────

class TestBanStatusResponse:
    def test_not_banned(self):
        resp = BanStatusResponse(is_banned=False)
        assert not resp.is_banned
        assert resp.ban is None

    def test_banned_with_details(self):
        now = datetime.now(timezone.utc)
        ban = BanResponse(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            community_id=uuid.uuid4(),
            banned_by=uuid.uuid4(),
            reason="Bad behavior",
            banned_until=now,
            created_at=now,
        )
        resp = BanStatusResponse(is_banned=True, ban=ban)
        assert resp.is_banned
        assert resp.ban.reason == "Bad behavior"


# ── RemoveMemberResponse ────────────────────────────────────────

class TestRemoveMemberResponse:
    def test_valid(self, fake_community):
        community_resp = CommunityResponse.model_validate(fake_community)
        resp = RemoveMemberResponse(
            message="Removed", community=community_resp,
        )
        assert resp.message == "Removed"


# ── MessageResponse ─────────────────────────────────────────────

class TestMessageResponseCommunity:
    def test_valid(self):
        resp = MessageResponse(message="ok")
        assert resp.message == "ok"
