import logging
from typing import List
from uuid import UUID

import httpx

from .config import settings

logger = logging.getLogger(__name__)


async def check_community_ban(community_id: UUID, user_id: UUID) -> bool:
    """Returns True if the user is banned."""
    try:
        url = f"{settings.COMMUNITY_SERVICE_URL}/v1/communities/{community_id}/members/{user_id}/ban"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return response.json().get("is_banned", False)
    except Exception as e:
        logger.error(f"Failed to check ban status: {e}")
    return False


async def check_community_membership(community_id: UUID, user_id: UUID) -> dict | None:
    """Returns member dict or None if not a member."""
    try:
        url = f"{settings.COMMUNITY_SERVICE_URL}/v1/communities/{community_id}/members/{user_id}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return response.json()
    except Exception as e:
        logger.error(f"Failed to check membership: {e}")
    return None


async def get_user_community_ids(user_id: UUID) -> List[UUID]:
    """Returns list of community UUIDs the user is a member of."""
    try:
        url = f"{settings.COMMUNITY_SERVICE_URL}/v1/communities/user/{user_id}/community-ids"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return [UUID(cid) for cid in response.json()]
    except Exception as e:
        logger.error(f"Failed to get user community IDs: {e}")
    return []


async def get_private_community_ids() -> List[UUID]:
    """Returns list of all private community UUIDs."""
    try:
        url = f"{settings.COMMUNITY_SERVICE_URL}/v1/communities/private-ids"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return [UUID(cid) for cid in response.json()]
    except Exception as e:
        logger.error(f"Failed to get private community IDs: {e}")
    return []


async def get_community_type(community_id: UUID) -> str | None:
    """Returns 'public' or 'private', or None on failure."""
    try:
        url = f"{settings.COMMUNITY_SERVICE_URL}/v1/communities/by-id/{community_id}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return response.json().get("community_type")
    except Exception as e:
        logger.error(f"Failed to get community type: {e}")
    return None
