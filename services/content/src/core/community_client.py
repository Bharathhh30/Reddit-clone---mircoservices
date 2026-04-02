import logging
from uuid import UUID

import httpx

from .config import settings

logger = logging.getLogger(__name__)


async def check_community_ban(community_id: UUID, user_id: UUID) -> bool:
    """Returns True if the user is banned."""
    try:
        url = f"{settings.COMMUNITY_SERVICE_URL}/communities/{community_id}/members/{user_id}/ban"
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
        url = f"{settings.COMMUNITY_SERVICE_URL}/communities/{community_id}/members/{user_id}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=5.0)
            if response.status_code == 200:
                return response.json()
    except Exception as e:
        logger.error(f"Failed to check membership: {e}")
    return None
