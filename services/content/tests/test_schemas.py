"""Tests for Content service Pydantic schemas."""
import uuid
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from src.core.enums import PostType, VoteType, VoteValue
from src.schemas.post import PostCreate, PostUpdate, PostResponse
from src.schemas.comment import CommentCreate, CommentUpdate, CommentResponse
from src.schemas.vote import VoteCreate, VoteResponse, VoteActionResponse


# ── PostCreate ───────────────────────────────────────────────────

class TestPostCreate:
    def test_text_post(self):
        p = PostCreate(
            title="My Post", body="Content here",
            community_id=uuid.uuid4(),
        )
        assert p.title == "My Post"
        assert p.media_url is None
        assert p.tags is None

    def test_with_tags(self):
        p = PostCreate(
            title="Tagged", body="x",
            community_id=uuid.uuid4(),
            tags=["python", "fastapi"],
        )
        assert len(p.tags) == 2

    def test_link_post(self):
        p = PostCreate(
            title="Link", link_url="https://example.com",
            community_id=uuid.uuid4(),
        )
        assert p.link_url == "https://example.com"

    def test_missing_title(self):
        with pytest.raises(ValidationError):
            PostCreate(body="no title", community_id=uuid.uuid4())  # type: ignore[call-arg]

    def test_missing_community_id(self):
        with pytest.raises(ValidationError):
            PostCreate(title="No community")  # type: ignore[call-arg]

    def test_invalid_community_id(self):
        with pytest.raises(ValidationError):
            PostCreate(title="Bad", community_id="not-a-uuid")  # type: ignore[arg-type]


# ── PostUpdate ───────────────────────────────────────────────────

class TestPostUpdate:
    def test_partial(self):
        u = PostUpdate(title="New Title")
        assert u.title == "New Title"
        assert u.body is None

    def test_empty(self):
        u = PostUpdate()
        assert u.title is None

    def test_update_tags(self):
        u = PostUpdate(tags=["new-tag"])
        assert u.tags == ["new-tag"]


# ── PostResponse ─────────────────────────────────────────────────

class TestPostResponse:
    def test_valid(self):
        now = datetime.now(timezone.utc)
        resp = PostResponse(
            id=uuid.uuid4(), title="T", body="B",
            media_url=None, link_url=None,
            post_type=PostType.TEXT,
            community_id=uuid.uuid4(),
            author_id=uuid.uuid4(),
            vote_score=10, comment_count=3,
            is_deleted=False, is_removed=False,
            created_at=now, updated_at=now,
        )
        assert resp.vote_score == 10
        assert resp.user_vote is None
        assert resp.tags == []

    def test_with_user_vote(self):
        now = datetime.now(timezone.utc)
        resp = PostResponse(
            id=uuid.uuid4(), title="T", body=None,
            media_url=None, link_url=None,
            post_type=PostType.IMAGE,
            community_id=uuid.uuid4(),
            author_id=uuid.uuid4(),
            vote_score=0, comment_count=0,
            is_deleted=False, is_removed=False,
            user_vote=1, tags=["art"],
            created_at=now, updated_at=now,
        )
        assert resp.user_vote == 1
        assert resp.tags == ["art"]

    def test_from_attributes(self, fake_post):
        resp = PostResponse.model_validate(fake_post)
        assert resp.title == "Test Post"


# ── CommentCreate ────────────────────────────────────────────────

class TestCommentCreate:
    def test_top_level(self):
        c = CommentCreate(
            content="Nice!", post_id=uuid.uuid4(),
        )
        assert c.parent_id is None

    def test_reply(self):
        c = CommentCreate(
            content="Reply", post_id=uuid.uuid4(),
            parent_id=uuid.uuid4(),
        )
        assert c.parent_id is not None

    def test_missing_content(self):
        with pytest.raises(ValidationError):
            CommentCreate(post_id=uuid.uuid4())  # type: ignore[call-arg]


# ── CommentUpdate ────────────────────────────────────────────────

class TestCommentUpdate:
    def test_valid(self):
        u = CommentUpdate(content="Edited")
        assert u.content == "Edited"

    def test_empty_content(self):
        with pytest.raises(ValidationError, match="content cannot be empty"):
            CommentUpdate(content="   ")

    def test_missing_content(self):
        with pytest.raises(ValidationError):
            CommentUpdate()  # type: ignore[call-arg]


# ── CommentResponse ──────────────────────────────────────────────

class TestCommentResponse:
    def test_valid(self):
        now = datetime.now(timezone.utc)
        resp = CommentResponse(
            id=uuid.uuid4(), content="Hello",
            post_id=uuid.uuid4(), author_id=uuid.uuid4(),
            parent_id=None, path="abc",
            depth=0, vote_score=3,
            is_deleted=False, is_edited=False,
            created_at=now,
        )
        assert resp.replies == []
        assert resp.user_vote is None

    def test_nested_replies(self):
        now = datetime.now(timezone.utc)
        child = CommentResponse(
            id=uuid.uuid4(), content="Reply",
            post_id=uuid.uuid4(), author_id=uuid.uuid4(),
            parent_id=uuid.uuid4(), path="a/b",
            depth=1, vote_score=0,
            is_deleted=False, is_edited=False,
            created_at=now,
        )
        parent = CommentResponse(
            id=uuid.uuid4(), content="Parent",
            post_id=uuid.uuid4(), author_id=uuid.uuid4(),
            parent_id=None, path="a",
            depth=0, vote_score=2,
            is_deleted=False, is_edited=False,
            created_at=now, replies=[child],
        )
        assert len(parent.replies) == 1
        assert parent.replies[0].content == "Reply"

    def test_from_attributes(self, fake_comment):
        resp = CommentResponse.model_validate(fake_comment)
        assert resp.content == "Great post!"


# ── VoteCreate ───────────────────────────────────────────────────

class TestVoteCreate:
    def test_upvote_post(self):
        v = VoteCreate(
            target_id=uuid.uuid4(),
            target_type=VoteType.POST,
            value=VoteValue.UPVOTE,
        )
        assert v.value == VoteValue.UPVOTE

    def test_downvote_comment(self):
        v = VoteCreate(
            target_id=uuid.uuid4(),
            target_type=VoteType.COMMENT,
            value=VoteValue.DOWNVOTE,
        )
        assert v.value == VoteValue.DOWNVOTE

    def test_invalid_value(self):
        with pytest.raises(ValidationError):
            VoteCreate(
                target_id=uuid.uuid4(),
                target_type=VoteType.POST,
                value=2,  # type: ignore[arg-type]
            )

    def test_invalid_type(self):
        with pytest.raises(ValidationError):
            VoteCreate(
                target_id=uuid.uuid4(),
                target_type="video",  # type: ignore[arg-type]
                value=VoteValue.UPVOTE,
            )


# ── VoteResponse ─────────────────────────────────────────────────

class TestVoteResponse:
    def test_valid(self):
        now = datetime.now(timezone.utc)
        resp = VoteResponse(
            id=uuid.uuid4(), user_id=uuid.uuid4(),
            target_id=uuid.uuid4(), target_type=VoteType.POST,
            value=VoteValue.UPVOTE, created_at=now,
        )
        assert resp.value == VoteValue.UPVOTE

    def test_from_attributes(self, fake_vote):
        resp = VoteResponse.model_validate(fake_vote)
        assert resp.target_type == VoteType.POST


# ── VoteActionResponse ───────────────────────────────────────────

class TestVoteActionResponse:
    def test_created(self):
        resp = VoteActionResponse(
            action="created", vote_score=5,
            vote=VoteResponse(
                id=uuid.uuid4(), user_id=uuid.uuid4(),
                target_id=uuid.uuid4(), target_type=VoteType.POST,
                value=VoteValue.UPVOTE,
                created_at=datetime.now(timezone.utc),
            ),
        )
        assert resp.action == "created"

    def test_removed(self):
        resp = VoteActionResponse(action="removed", vote_score=4, vote=None)
        assert resp.vote is None

    def test_invalid_action(self):
        with pytest.raises(ValidationError):
            VoteActionResponse(action="unknown", vote_score=0)
