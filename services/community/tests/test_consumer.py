import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4


COMMUNITY_ID = uuid4()
USER_ID = uuid4()


def _make_message(body: dict):
    msg = AsyncMock()
    msg.body = json.dumps(body).encode()
    msg.process = MagicMock(return_value=AsyncMock())
    # aio_pika uses async context manager for message.process()
    ctx = AsyncMock()
    ctx.__aenter__ = AsyncMock(return_value=None)
    ctx.__aexit__ = AsyncMock(return_value=None)
    msg.process.return_value = ctx
    return msg


@pytest.mark.asyncio
@patch("src.core.consumer.SessionLocal")
async def test_handle_post_created_increments(mock_session_local):
    from src.core.consumer import _handle_post_created

    community = MagicMock(post_count=5)
    db = AsyncMock()
    mock_session_local.return_value.__aenter__ = AsyncMock(return_value=db)
    mock_session_local.return_value.__aexit__ = AsyncMock(return_value=False)

    with patch("src.core.consumer.CommunityRepository") as MockRepo:
        repo_instance = AsyncMock()
        repo_instance.get_by_id.return_value = community
        MockRepo.return_value = repo_instance

        msg = _make_message({"community_id": str(COMMUNITY_ID)})
        await _handle_post_created(msg)

        repo_instance.get_by_id.assert_called_once_with(COMMUNITY_ID)
        assert community.post_count == 6
        db.commit.assert_called_once()


@pytest.mark.asyncio
@patch("src.core.consumer.SessionLocal")
async def test_handle_post_created_community_not_found(mock_session_local):
    from src.core.consumer import _handle_post_created

    db = AsyncMock()
    mock_session_local.return_value.__aenter__ = AsyncMock(return_value=db)
    mock_session_local.return_value.__aexit__ = AsyncMock(return_value=False)

    with patch("src.core.consumer.CommunityRepository") as MockRepo:
        repo_instance = AsyncMock()
        repo_instance.get_by_id.return_value = None
        MockRepo.return_value = repo_instance

        msg = _make_message({"community_id": str(COMMUNITY_ID)})
        await _handle_post_created(msg)
        db.commit.assert_not_called()


@pytest.mark.asyncio
@patch("src.core.consumer.SessionLocal")
async def test_handle_post_created_error(mock_session_local):
    from src.core.consumer import _handle_post_created

    mock_session_local.return_value.__aenter__ = AsyncMock(side_effect=Exception("db fail"))
    mock_session_local.return_value.__aexit__ = AsyncMock(return_value=False)

    msg = _make_message({"community_id": str(COMMUNITY_ID)})
    # Should not raise, just log
    await _handle_post_created(msg)


@pytest.mark.asyncio
@patch("src.core.consumer.SessionLocal")
async def test_handle_user_updated(mock_session_local):
    from src.core.consumer import _handle_user_updated

    db = AsyncMock()
    mock_session_local.return_value.__aenter__ = AsyncMock(return_value=db)
    mock_session_local.return_value.__aexit__ = AsyncMock(return_value=False)

    with patch("src.core.consumer.CommunityMemberRepository") as MockRepo:
        repo_instance = AsyncMock()
        MockRepo.return_value = repo_instance

        msg = _make_message({"user_id": str(USER_ID), "avatar_url": "http://new.png"})
        await _handle_user_updated(msg)

        repo_instance.update_avatar.assert_called_once_with(USER_ID, "http://new.png")


@pytest.mark.asyncio
@patch("src.core.consumer.SessionLocal")
async def test_handle_user_updated_error(mock_session_local):
    from src.core.consumer import _handle_user_updated

    mock_session_local.return_value.__aenter__ = AsyncMock(side_effect=Exception("db fail"))
    mock_session_local.return_value.__aexit__ = AsyncMock(return_value=False)

    msg = _make_message({"user_id": str(USER_ID), "avatar_url": "http://new.png"})
    await _handle_user_updated(msg)
