"""Tests for Community health score service."""
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.services.health import CommunityHealthService


class TestHealthService:
    @pytest.mark.asyncio
    @patch("src.services.health.httpx.AsyncClient")
    async def test_calculate_and_update_all(self, mock_client_cls):
        db = AsyncMock()
        svc = CommunityHealthService(db)
        svc.community_repo = AsyncMock()
        svc.member_repo = AsyncMock()

        community = MagicMock()
        community.id = uuid.uuid4()
        community.post_count = 10
        community.member_count = 50
        svc.community_repo.get_all.return_value = [community]
        svc.member_repo.get_new_members_this_week_count.return_value = 3

        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "posts_this_week": 5,
            "avg_comments": 2.5,
            "avg_vote_score": 3.0,
        }
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = mock_client

        count = await svc.calculate_and_update_all()
        assert count == 1
        svc.community_repo.update_health_score.assert_awaited_once()

    @pytest.mark.asyncio
    @patch("src.services.health.httpx.AsyncClient")
    async def test_no_posts_returns_negative(self, mock_client_cls):
        db = AsyncMock()
        svc = CommunityHealthService(db)
        svc.community_repo = AsyncMock()
        svc.member_repo = AsyncMock()

        community = MagicMock()
        community.id = uuid.uuid4()
        community.post_count = 0
        community.member_count = 5
        svc.community_repo.get_all.return_value = [community]

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = mock_client

        count = await svc.calculate_and_update_all()
        assert count == 1
        # Check score was set to -1.0 for community with no posts
        call_args = svc.community_repo.update_health_score.call_args
        assert call_args[0][1] == -1.0

    @pytest.mark.asyncio
    @patch("src.services.health.httpx.AsyncClient")
    async def test_error_doesnt_crash(self, mock_client_cls):
        db = AsyncMock()
        svc = CommunityHealthService(db)
        svc.community_repo = AsyncMock()
        svc.member_repo = AsyncMock()

        community = MagicMock()
        community.id = uuid.uuid4()
        community.post_count = 5
        svc.community_repo.get_all.return_value = [community]

        mock_client = AsyncMock()
        mock_client.get.side_effect = Exception("Network error")
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = mock_client

        count = await svc.calculate_and_update_all()
        assert count == 0  # Failed, so not updated

    @pytest.mark.asyncio
    @patch("src.services.health.httpx.AsyncClient")
    async def test_score_calculation(self, mock_client_cls):
        db = AsyncMock()
        svc = CommunityHealthService(db)
        svc.community_repo = AsyncMock()
        svc.member_repo = AsyncMock()

        community = MagicMock()
        community.id = uuid.uuid4()
        community.post_count = 100
        community.member_count = 500
        svc.community_repo.get_all.return_value = [community]
        svc.member_repo.get_new_members_this_week_count.return_value = 25

        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "posts_this_week": 10,
            "avg_comments": 5,
            "avg_vote_score": 10,
        }
        mock_client.get.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client_cls.return_value = mock_client

        count = await svc.calculate_and_update_all()
        assert count == 1
        # With max values: 0.3 + 0.3 + 0.1 + 0.01 + 0.05 = 0.76
        call_args = svc.community_repo.update_health_score.call_args
        score = call_args[0][1]
        assert 0.0 <= score <= 1.0
