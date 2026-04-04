from uuid import UUID

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from jose import JWTError

from ..core.connection_manager import manager
from ..core.security import decode_token

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/feed")
async def ws_feed(ws: WebSocket) -> None:
    """Public — broadcasts new_post events for the global feed."""
    await manager.connect("feed", ws)
    try:
        while True:
            await ws.receive_text()  # keep connection alive; client messages ignored
    except WebSocketDisconnect:
        manager.disconnect("feed", ws)


@router.websocket("/ws/community/{community_id}")
async def ws_community(ws: WebSocket, community_id: UUID) -> None:
    """Public — broadcasts new_post + vote_update for a community."""
    room = f"community:{community_id}"
    await manager.connect(room, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(room, ws)


@router.websocket("/ws/post/{post_id}")
async def ws_post(ws: WebSocket, post_id: UUID) -> None:
    """Public — broadcasts new_comment + vote_update for a post."""
    room = f"post:{post_id}"
    await manager.connect(room, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(room, ws)


@router.websocket("/ws/notifications")
async def ws_notifications(ws: WebSocket, token: str = Query(...)) -> None:
    """Authenticated — delivers notification payloads to a specific user."""
    try:
        payload = decode_token(token)
        user_id = UUID(payload["sub"])
    except (JWTError, KeyError, ValueError):
        await ws.accept()
        await ws.close(code=1008, reason="Invalid or expired token")
        return

    room = f"user:{user_id}"
    await manager.connect(room, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(room, ws)
