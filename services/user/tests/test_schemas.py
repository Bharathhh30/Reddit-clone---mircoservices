"""Tests for User service Pydantic schemas."""
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.schemas.user import UserProfileResponse, UpdateProfileRequest, MessageResponse


class TestUserProfileResponse:
    def test_valid(self):
        uid = uuid.uuid4()
        now = datetime.now(timezone.utc)
        resp = UserProfileResponse(
            id=uid, username="alice", name="Alice",
            about="Hi", avatar_url="https://img.com/a.png",
            karma=100, created_at=now,
        )
        assert resp.username == "alice"
        assert resp.karma == 100

    def test_optional_fields(self):
        resp = UserProfileResponse(
            id=uuid.uuid4(), username="bob", name="Bob",
            about=None, avatar_url=None, karma=0,
            created_at=datetime.now(timezone.utc),
        )
        assert resp.about is None
        assert resp.avatar_url is None

    def test_from_attributes(self):
        from unittest.mock import MagicMock

        obj = MagicMock()
        obj.id = uuid.uuid4()
        obj.username = "carol"
        obj.name = "Carol"
        obj.about = None
        obj.avatar_url = None
        obj.karma = 5
        obj.created_at = datetime.now(timezone.utc)
        resp = UserProfileResponse.model_validate(obj)
        assert resp.username == "carol"

    def test_missing_required(self):
        with pytest.raises(ValidationError):
            UserProfileResponse(id=uuid.uuid4(), username="x")  # type: ignore[call-arg]


class TestUpdateProfileRequest:
    def test_all_fields(self):
        req = UpdateProfileRequest(
            name="New Name", about="Updated bio",
            avatar_url="https://img.com/new.png",
        )
        assert req.name == "New Name"

    def test_partial_update(self):
        req = UpdateProfileRequest(name="Only Name")
        assert req.name == "Only Name"
        assert req.about is None
        assert req.avatar_url is None

    def test_empty_is_valid(self):
        req = UpdateProfileRequest()
        assert req.name is None
        assert req.about is None


class TestMessageResponse:
    def test_valid(self):
        resp = MessageResponse(message="done")
        assert resp.message == "done"
