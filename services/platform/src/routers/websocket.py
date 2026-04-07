import logging
from uuid import UUID

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from jose import JWTError

from ..core.connection_manager import manager
from ..core.security import decode_token
from ..core.redis import is_token_blacklisted

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/feed")
async def ws_feed(ws: WebSocket) -> None:
    """Public — broadcasts new_post events for the global feed."""
    await manager.connect("feed", ws)
    try:
        while True:
            data = await ws.receive_text()
            logger.info(f"[WS recv] feed: {data[:200]}")
    except WebSocketDisconnect:
        manager.disconnect("feed", ws)


@router.websocket("/ws/community/{community_id}")
async def ws_community(ws: WebSocket, community_id: UUID) -> None:
    """Public — broadcasts new_post + vote_update for a community."""
    room = f"community:{community_id}"
    await manager.connect(room, ws)
    try:
        while True:
            data = await ws.receive_text()
            logger.info(f"[WS recv] {room}: {data[:200]}")
    except WebSocketDisconnect:
        manager.disconnect(room, ws)


@router.websocket("/ws/post/{post_id}")
async def ws_post(ws: WebSocket, post_id: UUID) -> None:
    """Public — broadcasts new_comment + vote_update for a post."""
    room = f"post:{post_id}"
    logger.info(f"[WS] new client connecting to room={room}")
    await manager.connect(room, ws)
    try:
        while True:
            data = await ws.receive_text()
            logger.info(f"[WS recv] {room}: {data[:200]}")
    except WebSocketDisconnect:
        logger.info(f"[WS] client disconnected from room={room}")
        manager.disconnect(room, ws)


@router.websocket("/ws/notifications")
async def ws_notifications(ws: WebSocket, token: str = Query(...)) -> None:
    """Authenticated — delivers notification payloads to a specific user."""
    try:
        payload = decode_token(token)
        if await is_token_blacklisted(token):
            raise ValueError("Token has been revoked")
        user_id = UUID(payload["sub"])
    except (JWTError, KeyError, ValueError) as exc:
        logger.warning(f"[WS] ❌ notifications token rejected: {exc}")
        await ws.accept()
        await ws.close(code=1008, reason="Invalid or expired token")
        return

    room = f"user:{user_id}"
    logger.info(f"[WS] notifications authenticated: user={user_id}, room={room}")
    await manager.connect(room, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(room, ws)
