"""Tests for Content service repositories."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.repositories.post import PostRepository
from src.repositories.comment import CommentRepository
from src.repositories.vote import VoteRepository
from src.repositories.tag import TagRepository
from src.core.enums import VoteType, VoteValue


# ═══════════════════════════════════════════════════════════════
#  PostRepository
# ═══════════════════════════════════════════════════════════════

class TestPostRepository:
    @pytest.fixture
    def repo(self):
        db = AsyncMock()
        return PostRepository(db)

    @pytest.mark.asyncio
    async def test_create(self, repo):
        repo.db.flush = AsyncMock()
        repo.db.refresh = AsyncMock()
        result = await repo.create(title="Test", body="Body")
        repo.db.add.assert_called_once()
        repo.db.flush.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_get_by_id(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_by_id(uuid.uuid4())
        assert result is not None

    @pytest.mark.asyncio
    async def test_list_by_community_new(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_by_community(uuid.uuid4(), sort="new")
        assert result == []

    @pytest.mark.asyncio
    async def test_list_by_community_top(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_by_community(uuid.uuid4(), sort="top")
        assert result == []

    @pytest.mark.asyncio
    async def test_list_by_community_hot(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_by_community(uuid.uuid4(), sort="hot")
        assert result == []

    @pytest.mark.asyncio
    async def test_list_by_author(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_by_author(uuid.uuid4())
        assert result == []

    @pytest.mark.asyncio
    async def test_list_feed_with_community_ids(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_feed(community_ids=[uuid.uuid4()])
        assert result == []

    @pytest.mark.asyncio
    async def test_list_feed_sort_new(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_feed(sort="new")
        assert result == []

    @pytest.mark.asyncio
    async def test_list_feed_sort_top(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_feed(sort="top")
        assert result == []

    @pytest.mark.asyncio
    async def test_list_removed_by_community(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_removed_by_community(uuid.uuid4())
        assert result == []

    @pytest.mark.asyncio
    async def test_update(self, repo):
        post = MagicMock()
        repo.db.flush = AsyncMock()
        repo.db.refresh = AsyncMock()
        result = await repo.update(post, title="New")
        assert post.title == "New"

    @pytest.mark.asyncio
    async def test_delete(self, repo):
        post = MagicMock()
        repo.db.delete = AsyncMock()
        repo.db.flush = AsyncMock()
        await repo.delete(post)
        repo.db.delete.assert_awaited_once_with(post)

    @pytest.mark.asyncio
    async def test_increment_comment_count(self, repo):
        post = MagicMock(comment_count=5)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = post
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.flush = AsyncMock()
        await repo.increment_comment_count(uuid.uuid4())
        assert post.comment_count == 6

    @pytest.mark.asyncio
    async def test_decrement_comment_count(self, repo):
        post = MagicMock(comment_count=5)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = post
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.flush = AsyncMock()
        await repo.decrement_comment_count(uuid.uuid4())
        assert post.comment_count == 4

    @pytest.mark.asyncio
    async def test_decrement_comment_count_zero(self, repo):
        post = MagicMock(comment_count=0)
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = post
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.flush = AsyncMock()
        await repo.decrement_comment_count(uuid.uuid4())
        assert post.comment_count == 0

    @pytest.mark.asyncio
    async def test_update_author_avatar(self, repo):
        repo.db.execute = AsyncMock()
        repo.db.flush = AsyncMock()
        await repo.update_author_avatar(uuid.uuid4(), "http://new.png", username="newuser")
        repo.db.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_author_avatar_no_username(self, repo):
        repo.db.execute = AsyncMock()
        repo.db.flush = AsyncMock()
        await repo.update_author_avatar(uuid.uuid4(), "http://new.png")
        repo.db.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_increment_comment_count_not_found(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.flush = AsyncMock()
        await repo.increment_comment_count(uuid.uuid4())
        repo.db.flush.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_decrement_comment_count_not_found(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.flush = AsyncMock()
        await repo.decrement_comment_count(uuid.uuid4())
        repo.db.flush.assert_not_awaited()


# ═══════════════════════════════════════════════════════════════
#  CommentRepository
# ═══════════════════════════════════════════════════════════════

class TestCommentRepository:
    @pytest.fixture
    def repo(self):
        db = AsyncMock()
        return CommentRepository(db)

    @pytest.mark.asyncio
    async def test_create(self, repo):
        repo.db.flush = AsyncMock()
        repo.db.refresh = AsyncMock()
        result = await repo.create(content="Hello", post_id=uuid.uuid4())
        repo.db.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_by_id(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_by_id(uuid.uuid4())
        assert result is not None

    @pytest.mark.asyncio
    async def test_list_by_post(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_by_post(uuid.uuid4())
        assert result == []

    @pytest.mark.asyncio
    async def test_update(self, repo):
        comment = MagicMock()
        repo.db.flush = AsyncMock()
        repo.db.refresh = AsyncMock()
        result = await repo.update(comment, content="Edited")
        assert comment.content == "Edited"

    @pytest.mark.asyncio
    async def test_soft_delete(self, repo):
        comment = MagicMock()
        repo.db.flush = AsyncMock()
        repo.db.refresh = AsyncMock()
        result = await repo.soft_delete(comment)
        assert comment.is_deleted is True
        assert comment.content == "[deleted]"
        assert comment.author_id is None

    @pytest.mark.asyncio
    async def test_list_by_author(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.list_by_author(uuid.uuid4())
        assert result == []

    @pytest.mark.asyncio
    async def test_update_author_info(self, repo):
        repo.db.execute = AsyncMock()
        repo.db.flush = AsyncMock()
        await repo.update_author_info(uuid.uuid4(), "http://new.png", username="newuser")
        repo.db.execute.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_update_author_info_no_username(self, repo):
        repo.db.execute = AsyncMock()
        repo.db.flush = AsyncMock()
        await repo.update_author_info(uuid.uuid4(), "http://new.png")
        repo.db.execute.assert_awaited_once()


# ═══════════════════════════════════════════════════════════════
#  VoteRepository
# ═══════════════════════════════════════════════════════════════

class TestVoteRepository:
    @pytest.fixture
    def repo(self):
        db = AsyncMock()
        return VoteRepository(db)

    @pytest.mark.asyncio
    async def test_get_vote(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = MagicMock()
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_vote(uuid.uuid4(), uuid.uuid4(), VoteType.POST)
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_user_votes_empty_targets(self, repo):
        result = await repo.get_user_votes_for_targets(uuid.uuid4(), [], VoteType.POST)
        assert result == {}

    @pytest.mark.asyncio
    async def test_get_user_votes_for_targets(self, repo):
        tid = uuid.uuid4()
        row = MagicMock()
        row.target_id = tid
        row.value = MagicMock()
        row.value.value = 1
        mock_result = MagicMock()
        mock_result.all.return_value = [row]
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_user_votes_for_targets(uuid.uuid4(), [tid], VoteType.POST)
        assert result[tid] == 1

    @pytest.mark.asyncio
    async def test_create(self, repo):
        repo.db.flush = AsyncMock()
        repo.db.refresh = AsyncMock()
        result = await repo.create(user_id=uuid.uuid4(), target_id=uuid.uuid4())
        repo.db.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_value(self, repo):
        vote = MagicMock()
        repo.db.flush = AsyncMock()
        repo.db.refresh = AsyncMock()
        await repo.update_value(vote, VoteValue.DOWNVOTE)
        assert vote.value == VoteValue.DOWNVOTE

    @pytest.mark.asyncio
    async def test_delete(self, repo):
        vote = MagicMock()
        repo.db.delete = AsyncMock()
        repo.db.flush = AsyncMock()
        await repo.delete(vote)
        repo.db.delete.assert_awaited_once_with(vote)


# ═══════════════════════════════════════════════════════════════
#  TagRepository
# ═══════════════════════════════════════════════════════════════

class TestTagRepository:
    @pytest.fixture
    def repo(self):
        db = AsyncMock()
        return TagRepository(db)

    @pytest.mark.asyncio
    async def test_get_or_create_existing(self, repo):
        existing_tag = MagicMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = existing_tag
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_or_create("Python")
        assert result == existing_tag
        repo.db.add.assert_not_called()

    @pytest.mark.asyncio
    async def test_get_or_create_new(self, repo):
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.flush = AsyncMock()
        result = await repo.get_or_create("NewTag")
        repo.db.add.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_or_create_many(self, repo):
        tag1 = MagicMock()
        tag2 = MagicMock()
        mock_result1 = MagicMock()
        mock_result1.scalar_one_or_none.return_value = tag1
        mock_result2 = MagicMock()
        mock_result2.scalar_one_or_none.return_value = tag2
        repo.db.execute = AsyncMock(side_effect=[mock_result1, mock_result2])
        result = await repo.get_or_create_many(["tag1", "tag2"])
        assert len(result) == 2

    @pytest.mark.asyncio
    async def test_set_post_tags(self, repo):
        tag = MagicMock()
        tag.name = "python"
        tag.id = uuid.uuid4()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = tag
        repo.db.execute = AsyncMock(return_value=mock_result)
        repo.db.flush = AsyncMock()
        result = await repo.set_post_tags(uuid.uuid4(), ["python"])
        assert result == ["python"]

    @pytest.mark.asyncio
    async def test_set_post_tags_empty(self, repo):
        repo.db.execute = AsyncMock()
        repo.db.flush = AsyncMock()
        result = await repo.set_post_tags(uuid.uuid4(), [])
        assert result == []

    @pytest.mark.asyncio
    async def test_get_post_tags(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = ["python", "fastapi"]
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_post_tags(uuid.uuid4())
        assert result == ["python", "fastapi"]

    @pytest.mark.asyncio
    async def test_get_posts_tags(self, repo):
        pid = uuid.uuid4()
        mock_result = MagicMock()
        mock_result.all.return_value = [(pid, "python")]
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_posts_tags([pid])
        assert result[pid] == ["python"]

    @pytest.mark.asyncio
    async def test_get_posts_tags_empty(self, repo):
        result = await repo.get_posts_tags([])
        assert result == {}

    @pytest.mark.asyncio
    async def test_get_post_ids_by_tag(self, repo):
        scalars = MagicMock()
        scalars.all.return_value = [uuid.uuid4()]
        mock_result = MagicMock()
        mock_result.scalars.return_value = scalars
        repo.db.execute = AsyncMock(return_value=mock_result)
        result = await repo.get_post_ids_by_tag("python")
        assert len(result) == 1
