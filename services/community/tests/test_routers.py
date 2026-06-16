import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.routers.v1 import router as v1_router
from src.core.dependencies import get_current_user, get_community_service, AuthUser
from src.core.enums import CommunityType, CommunityRole, MemberStatus
from src.database import get_db


USER_ID = uuid4()
TARGET_ID = uuid4()
COMMUNITY_ID = uuid4()
MEMBER_ID = uuid4()
NOW = datetime(2025, 1, 1)

auth_user = AuthUser(id=USER_ID, username="testuser", avatar_url="http://avatar.png")


def _community_mock(**overrides):
    defaults = dict(
        id=COMMUNITY_ID, title="Test", slug="test", description="desc",
        rules=None, creator_id=USER_ID, avatar_url=None,
        community_type=CommunityType.PUBLIC, karma_threshold=0,
        member_count=1, post_count=0, health_score=0.0,
        is_active=True, created_at=NOW,
    )
    defaults.update(overrides)
    return MagicMock(**defaults)


def _member_mock(**overrides):
    defaults = dict(
        id=MEMBER_ID, user_id=TARGET_ID, community_id=COMMUNITY_ID,
        role=CommunityRole.MEMBER, status=MemberStatus.ACTIVE,
        username="target", avatar_url="", joined_at=NOW,
    )
    defaults.update(overrides)
    return MagicMock(**defaults)


@pytest.fixture
def mock_service():
    return AsyncMock()


@pytest.fixture
def client(mock_service):
    app = FastAPI()
    app.include_router(v1_router)
    app.dependency_overrides[get_db] = lambda: AsyncMock()
    app.dependency_overrides[get_current_user] = lambda: auth_user
    app.dependency_overrides[get_community_service] = lambda: mock_service
    return TestClient(app)


# --- Create ---
def test_create_community(client, mock_service):
    mock_service.create_community.return_value = _community_mock()
    resp = client.post("/v1/communities/", json={
        "title": "Test", "description": "desc", "community_type": "public"
    })
    assert resp.status_code == 201
    mock_service.create_community.assert_called_once()


# --- List ---
def test_list_communities(client, mock_service):
    mock_service.get_all.return_value = []
    resp = client.get("/v1/communities/")
    assert resp.status_code == 200
    assert resp.json() == []


# --- Health score recalculate ---
def test_recalculate_health_scores(client, mock_service):
    with patch("src.services.health.CommunityHealthService") as MockHealth:
        instance = AsyncMock()
        instance.calculate_and_update_all.return_value = 5
        MockHealth.return_value = instance
        # The import in the endpoint is dynamic, so patch at the source module
        with patch.dict("sys.modules", {}):
            resp = client.post("/v1/communities/health-scores/recalculate")
    assert resp.status_code == 200


# --- My memberships ---
def test_my_memberships(client, mock_service):
    mock_service.get_my_memberships.return_value = []
    resp = client.get("/v1/communities/my-memberships")
    assert resp.status_code == 200
    mock_service.get_my_memberships.assert_called_once_with(USER_ID)


# --- User community IDs ---
def test_get_user_community_ids(client, mock_service):
    m = MagicMock()
    m.community_id = COMMUNITY_ID
    mock_service.get_my_memberships.return_value = [m]
    resp = client.get(f"/v1/communities/user/{USER_ID}/community-ids")
    assert resp.status_code == 200
    assert resp.json() == [str(COMMUNITY_ID)]


# --- Private IDs ---
def test_get_private_community_ids(client, mock_service):
    mock_service.repo.get_private_community_ids.return_value = [COMMUNITY_ID]
    resp = client.get("/v1/communities/private-ids")
    assert resp.status_code == 200
    assert resp.json() == [str(COMMUNITY_ID)]


# --- Get by ID ---
def test_get_community_by_id(client, mock_service):
    mock_service.repo.get_by_id.return_value = _community_mock()
    resp = client.get(f"/v1/communities/by-id/{COMMUNITY_ID}")
    assert resp.status_code == 200


def test_get_community_by_id_not_found(client, mock_service):
    mock_service.repo.get_by_id.return_value = None
    resp = client.get(f"/v1/communities/by-id/{COMMUNITY_ID}")
    assert resp.status_code == 404


# --- Get by slug ---
def test_get_community_by_slug(client, mock_service):
    mock_service.get_by_slug.return_value = _community_mock()
    resp = client.get("/v1/communities/test")
    assert resp.status_code == 200


# --- Update ---
def test_update_community(client, mock_service):
    mock_service.update_community.return_value = _community_mock(title="Updated")
    resp = client.put(f"/v1/communities/{COMMUNITY_ID}", json={"title": "Updated"})
    assert resp.status_code == 200


# --- Delete ---
def test_delete_community(client, mock_service):
    mock_service.delete_community.return_value = None
    resp = client.delete(f"/v1/communities/{COMMUNITY_ID}")
    assert resp.status_code == 200
    assert resp.json()["message"] == "Community deleted"


# --- Join ---
def test_join_community(client, mock_service):
    mock_service.join_community.return_value = _community_mock(member_count=2)
    resp = client.post(f"/v1/communities/{COMMUNITY_ID}/join")
    assert resp.status_code == 200


# --- Leave ---
def test_leave_community(client, mock_service):
    mock_service.leave_community.return_value = _community_mock(member_count=0)
    resp = client.delete(f"/v1/communities/{COMMUNITY_ID}/leave")
    assert resp.status_code == 200


# --- Members ---
def test_get_members(client, mock_service):
    mock_service.get_all_members.return_value = []
    resp = client.get(f"/v1/communities/{COMMUNITY_ID}/members")
    assert resp.status_code == 200


# --- Update member role ---
def test_update_member_role(client, mock_service):
    mock_service.update_member_role.return_value = _member_mock(role=CommunityRole.MODERATOR)
    resp = client.put(
        f"/v1/communities/{COMMUNITY_ID}/members/{TARGET_ID}/role",
        json={"role": "moderator"},
    )
    assert resp.status_code == 200


# --- Remove member ---
def test_remove_member(client, mock_service):
    mock_service.remove_member.return_value = MagicMock(
        message="Member removed",
        community=_community_mock(),
    )
    resp = client.post(
        f"/v1/communities/{COMMUNITY_ID}/members/{TARGET_ID}/remove",
        json={"reason": "spam"},
    )
    assert resp.status_code == 200


# --- Ban member ---
def test_ban_member(client, mock_service):
    mock_service.ban_member.return_value = MagicMock(
        id=uuid4(), community_id=COMMUNITY_ID, user_id=TARGET_ID,
        banned_by=USER_ID, username="target", reason="spam",
        banned_until=NOW, revoked_at=None, created_at=NOW,
    )
    resp = client.post(
        f"/v1/communities/{COMMUNITY_ID}/members/{TARGET_ID}/ban",
        json={"reason": "spam"},
    )
    assert resp.status_code == 201


# --- Unban member ---
def test_unban_member(client, mock_service):
    mock_service.unban_member.return_value = None
    resp = client.delete(f"/v1/communities/{COMMUNITY_ID}/members/{TARGET_ID}/ban")
    assert resp.status_code == 200
    assert resp.json()["message"] == "User unbanned successfully"


# --- Ban status ---
def test_get_ban_status(client, mock_service):
    mock_service.get_ban_status.return_value = MagicMock(
        is_banned=False, is_removed=False, ban=None,
    )
    resp = client.get(f"/v1/communities/{COMMUNITY_ID}/members/{TARGET_ID}/ban")
    assert resp.status_code == 200


# --- Banned members ---
def test_get_banned_members(client, mock_service):
    mock_service.get_banned_members.return_value = []
    resp = client.get(f"/v1/communities/{COMMUNITY_ID}/banned")
    assert resp.status_code == 200


# --- Get member ---
def test_get_member(client, mock_service):
    mock_service.get_member.return_value = None
    resp = client.get(f"/v1/communities/{COMMUNITY_ID}/members/{TARGET_ID}")
    assert resp.status_code == 200


# --- Pending requests ---
def test_get_pending_requests(client, mock_service):
    mock_service.get_pending_requests.return_value = []
    resp = client.get(f"/v1/communities/{COMMUNITY_ID}/pending")
    assert resp.status_code == 200


# --- Approve request ---
def test_approve_request(client, mock_service):
    mock_service.approve_request.return_value = _community_mock(community_type=CommunityType.PRIVATE, member_count=2)
    resp = client.post(f"/v1/communities/{COMMUNITY_ID}/pending/{TARGET_ID}/approve")
    assert resp.status_code == 200


# --- Reject request ---
def test_reject_request(client, mock_service):
    mock_service.reject_request.return_value = MagicMock(message="Request rejected")
    resp = client.delete(f"/v1/communities/{COMMUNITY_ID}/pending/{TARGET_ID}/reject")
    assert resp.status_code == 200
    assert resp.json()["message"] is not None
