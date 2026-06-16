"""Tests for Content service business logic (posts, comments, votes)."""
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.core.enums import PostType, VoteType, VoteValue
from src.schemas.post import PostCreate, PostUpdate, PostResponse
from src.schemas.comment import CommentCreate, CommentUpdate, CommentResponse
from src.schemas.vote import VoteCreate, VoteActionResponse
from src.services.post import PostService
from src.services.comment import CommentService
from src.services.vote import VoteService


# ═══════════════════════════════════════════════════════════════
#  PostService
# ═══════════════════════════════════════════════════════════════

def _post_service() -> PostService:
    svc = PostService(AsyncMock())
    svc.repo = AsyncMock()
    svc.vote_repo = AsyncMock()
    svc.tag_repo = AsyncMock()
    return svc


class TestPostServiceCreate:
    @pytest.mark.asyncio
    @patch("src.services.post.invalidate_pattern", new_callable=AsyncMock)
    @patch("src.services.post.publish_post_created", new_callable=AsyncMock)
    @patch("src.services.post.check_community_ban", new_callable=AsyncMock, return_value=False)
    @patch("src.services.post.check_community_membership", new_callable=AsyncMock, return_value=True)
    async def test_create_success(self, mock_member, mock_ban, mock_pub, mock_inv, fake_post):
        svc = _post_service()
        svc.repo.create.return_value = fake_post
        svc.tag_repo.get_post_tags.return_value = []

        data = PostCreate(
            title="Test Post", body="Hello",
            community_id=fake_post.community_id,
        )
        result = await svc.create_post(data, fake_post.author_id, "poster")
        assert isinstance(result, PostResponse)
        svc.repo.create.assert_awaited_once()
        mock_pub.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.services.post.check_community_ban", new_callable=AsyncMock, return_value=True)
    async def test_create_banned(self, mock_ban, fake_post):
        svc = _post_service()
        data = PostCreate(
            title="X", body="Y",
            community_id=fake_post.community_id,
        )
        with pytest.raises(Exception, match="banned"):
            await svc.create_post(data, fake_post.author_id)

    @pytest.mark.asyncio
    @patch("src.services.post.check_community_ban", new_callable=AsyncMock, return_value=False)
    @patch("src.services.post.check_community_membership", new_callable=AsyncMock, return_value=False)
    async def test_create_not_member(self, mock_member, mock_ban, fake_post):
        svc = _post_service()
        data = PostCreate(
            title="X", body="Y",
            community_id=fake_post.community_id,
        )
        with pytest.raises(Exception, match="member"):
            await svc.create_post(data, fake_post.author_id)


class TestPostServiceGet:
    @pytest.mark.asyncio
    @patch("src.services.post.get_community_type", new_callable=AsyncMock, return_value="public")
    @patch("src.services.post.get_cached", new_callable=AsyncMock, return_value=None)
    @patch("src.services.post.set_cached", new_callable=AsyncMock)
    async def test_get_existing(self, mock_set, mock_get, mock_type, fake_post):
        svc = _post_service()
        svc.repo.get_by_id.return_value = fake_post
        svc.tag_repo.get_post_tags.return_value = []

        result = await svc.get_post(fake_post.id)
        assert isinstance(result, PostResponse)

    @pytest.mark.asyncio
    @patch("src.services.post.get_cached", new_callable=AsyncMock, return_value=None)
    async def test_get_not_found(self, mock_cache):
        svc = _post_service()
        svc.repo.get_by_id.return_value = None

        with pytest.raises(Exception, match="Post not found"):
            await svc.get_post(uuid.uuid4())

    @pytest.mark.asyncio
    @patch("src.services.post.get_community_type", new_callable=AsyncMock, return_value="public")
    @patch("src.services.post.get_cached", new_callable=AsyncMock, return_value=None)
    @patch("src.services.post.set_cached", new_callable=AsyncMock)
    async def test_get_removed_not_cached(self, mock_set, mock_get, mock_type, fake_post):
        svc = _post_service()
        fake_post.is_removed = True
        svc.repo.get_by_id.return_value = fake_post
        svc.tag_repo.get_post_tags.return_value = []

        result = await svc.get_post(fake_post.id)
        assert result.is_removed is True
        mock_set.assert_not_awaited()


class TestPostServiceUpdate:
    @pytest.mark.asyncio
    @patch("src.services.post.invalidate_pattern", new_callable=AsyncMock)
    @patch("src.services.post.invalidate", new_callable=AsyncMock)
    @patch("src.services.post.publish_post_updated", new_callable=AsyncMock)
    async def test_update_success(self, mock_pub, mock_inv, mock_inv_p, fake_post, author_id):
        svc = _post_service()
        svc.repo.get_by_id.return_value = fake_post
        svc.repo.update.return_value = fake_post
        svc.tag_repo.get_post_tags.return_value = []

        data = PostUpdate(title="Updated")
        result = await svc.update_post(fake_post.id, data, author_id)
        assert isinstance(result, PostResponse)

    @pytest.mark.asyncio
    async def test_update_not_author(self, fake_post):
        svc = _post_service()
        svc.repo.get_by_id.return_value = fake_post

        with pytest.raises(Exception, match="Not the post author"):
            await svc.update_post(fake_post.id, PostUpdate(title="X"), uuid.uuid4())

    @pytest.mark.asyncio
    async def test_update_not_found(self):
        svc = _post_service()
        svc.repo.get_by_id.return_value = None

        with pytest.raises(Exception, match="Post not found"):
            await svc.update_post(uuid.uuid4(), PostUpdate(title="X"), uuid.uuid4())


class TestPostServiceDelete:
    @pytest.mark.asyncio
    @patch("src.services.post.invalidate_pattern", new_callable=AsyncMock)
    @patch("src.services.post.invalidate", new_callable=AsyncMock)
    async def test_delete_success(self, mock_inv, mock_inv_p, fake_post, author_id):
        svc = _post_service()
        svc.repo.get_by_id.return_value = fake_post

        await svc.delete_post(fake_post.id, author_id)
        svc.repo.update.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_not_author(self, fake_post):
        svc = _post_service()
        svc.repo.get_by_id.return_value = fake_post

        with pytest.raises(Exception, match="Not the post author"):
            await svc.delete_post(fake_post.id, uuid.uuid4())

    @pytest.mark.asyncio
    async def test_delete_not_found(self):
        svc = _post_service()
        svc.repo.get_by_id.return_value = None

        with pytest.raises(Exception, match="Post not found"):
            await svc.delete_post(uuid.uuid4(), uuid.uuid4())


# ═══════════════════════════════════════════════════════════════
#  CommentService
# ═══════════════════════════════════════════════════════════════

def _comment_service() -> CommentService:
    svc = CommentService(AsyncMock())
    svc.comment_repo = AsyncMock()
    svc.post_repo = AsyncMock()
    svc.vote_repo = AsyncMock()
    return svc


class TestCommentServiceCreate:
    @pytest.mark.asyncio
    @patch("src.services.comment.publish_comment_created", new_callable=AsyncMock)
    @patch("src.services.comment.check_community_ban", new_callable=AsyncMock, return_value=False)
    @patch("src.services.comment.get_community_type", new_callable=AsyncMock, return_value="public")
    async def test_create_top_level(self, mock_type, mock_ban, mock_pub, fake_post, fake_comment):
        svc = _comment_service()
        svc.post_repo.get_by_id.return_value = fake_post
        svc.comment_repo.create.return_value = fake_comment
        svc.comment_repo.update.return_value = fake_comment

        data = CommentCreate(content="Hello", post_id=fake_post.id)
        result = await svc.create_comment(data, uuid.uuid4(), "user1")
        assert isinstance(result, CommentResponse)
        mock_pub.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_create_on_removed_post(self, fake_post):
        svc = _comment_service()
        fake_post.is_removed = True
        svc.post_repo.get_by_id.return_value = fake_post

        with pytest.raises(Exception, match="Post not found"):
            await svc.create_comment(
                CommentCreate(content="X", post_id=fake_post.id),
                uuid.uuid4(),
            )

    @pytest.mark.asyncio
    @patch("src.services.comment.check_community_ban", new_callable=AsyncMock, return_value=True)
    async def test_create_banned_user(self, mock_ban, fake_post):
        svc = _comment_service()
        svc.post_repo.get_by_id.return_value = fake_post

        with pytest.raises(Exception, match="banned"):
            await svc.create_comment(
                CommentCreate(content="X", post_id=fake_post.id),
                uuid.uuid4(),
            )

    @pytest.mark.asyncio
    @patch("src.services.comment.publish_comment_created", new_callable=AsyncMock)
    @patch("src.services.comment.check_community_ban", new_callable=AsyncMock, return_value=False)
    @patch("src.services.comment.get_community_type", new_callable=AsyncMock, return_value="public")
    async def test_create_with_mentions(self, mock_type, mock_ban, mock_pub, fake_post, fake_comment):
        svc = _comment_service()
        fake_comment.content = "Hello @alice and @bob"
        svc.post_repo.get_by_id.return_value = fake_post
        svc.comment_repo.create.return_value = fake_comment
        svc.comment_repo.update.return_value = fake_comment

        data = CommentCreate(content="Hello @alice and @bob", post_id=fake_post.id)
        await svc.create_comment(data, uuid.uuid4(), "user1")

        call_kwargs = mock_pub.call_args[1]
        mentioned = call_kwargs.get("mentioned_usernames", [])
        assert "alice" in mentioned
        assert "bob" in mentioned


class TestCommentServiceUpdate:
    @pytest.mark.asyncio
    async def test_update_success(self, fake_comment, author_id):
        svc = _comment_service()
        svc.comment_repo.get_by_id.return_value = fake_comment
        updated = MagicMock()
        updated.id = fake_comment.id
        updated.content = "Edited"
        updated.post_id = fake_comment.post_id
        updated.author_id = author_id
        updated.author_username = "commenter"
        updated.author_avatar_url = None
        updated.parent_id = None
        updated.path = str(fake_comment.id)
        updated.depth = 0
        updated.vote_score = 1
        updated.is_deleted = False
        updated.is_edited = True
        updated.created_at = fake_comment.created_at
        svc.comment_repo.update.return_value = updated

        result = await svc.update_comment(fake_comment.id, CommentUpdate(content="Edited"), author_id)
        assert isinstance(result, CommentResponse)

    @pytest.mark.asyncio
    async def test_update_not_author(self, fake_comment):
        svc = _comment_service()
        svc.comment_repo.get_by_id.return_value = fake_comment

        with pytest.raises(Exception):
            await svc.update_comment(fake_comment.id, CommentUpdate(content="X"), uuid.uuid4())


# ═══════════════════════════════════════════════════════════════
#  VoteService
# ═══════════════════════════════════════════════════════════════

def _vote_service() -> VoteService:
    svc = VoteService(AsyncMock())
    svc.vote_repo = AsyncMock()
    svc.post_repo = AsyncMock()
    svc.comment_repo = AsyncMock()
    return svc


class TestVoteServiceCast:
    @pytest.mark.asyncio
    @patch("src.services.vote.publish_vote_cast", new_callable=AsyncMock)
    @patch("src.services.vote.check_community_ban", new_callable=AsyncMock, return_value=False)
    async def test_new_upvote(self, mock_ban, mock_pub, fake_post, fake_vote):
        svc = _vote_service()
        svc.post_repo.get_by_id.return_value = fake_post
        svc.vote_repo.get_vote.side_effect = [None, fake_vote]

        data = VoteCreate(
            target_id=fake_post.id,
            target_type=VoteType.POST,
            value=VoteValue.UPVOTE,
        )
        result = await svc.cast_vote(data, uuid.uuid4())
        assert isinstance(result, VoteActionResponse)
        assert result.action == "created"

    @pytest.mark.asyncio
    @patch("src.services.vote.publish_vote_cast", new_callable=AsyncMock)
    @patch("src.services.vote.check_community_ban", new_callable=AsyncMock, return_value=False)
    async def test_undo_vote(self, mock_ban, mock_pub, fake_post, fake_vote):
        svc = _vote_service()
        svc.post_repo.get_by_id.return_value = fake_post
        fake_vote.value = VoteValue.UPVOTE
        svc.vote_repo.get_vote.return_value = fake_vote

        data = VoteCreate(
            target_id=fake_post.id,
            target_type=VoteType.POST,
            value=VoteValue.UPVOTE,
        )
        result = await svc.cast_vote(data, fake_vote.user_id)
        assert result.action == "removed"

    @pytest.mark.asyncio
    @patch("src.services.vote.publish_vote_cast", new_callable=AsyncMock)
    @patch("src.services.vote.check_community_ban", new_callable=AsyncMock, return_value=False)
    async def test_flip_vote(self, mock_ban, mock_pub, fake_post, fake_vote):
        svc = _vote_service()
        svc.post_repo.get_by_id.return_value = fake_post
        fake_vote.value = VoteValue.UPVOTE
        svc.vote_repo.get_vote.return_value = fake_vote
        svc.vote_repo.update.return_value = fake_vote

        data = VoteCreate(
            target_id=fake_post.id,
            target_type=VoteType.POST,
            value=VoteValue.DOWNVOTE,
        )
        result = await svc.cast_vote(data, fake_vote.user_id)
        assert result.action == "flipped"

    @pytest.mark.asyncio
    @patch("src.services.vote.check_community_ban", new_callable=AsyncMock, return_value=True)
    async def test_vote_banned(self, mock_ban, fake_post):
        svc = _vote_service()
        svc.post_repo.get_by_id.return_value = fake_post

        with pytest.raises(Exception, match="banned"):
            await svc.cast_vote(
                VoteCreate(target_id=fake_post.id, target_type=VoteType.POST, value=VoteValue.UPVOTE),
                uuid.uuid4(),
            )
