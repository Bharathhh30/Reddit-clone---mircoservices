

from fastapi import APIRouter, WebSocketDisconnect, Query, WebSocket
from jose import JWTError, jwt
from src.core.config import settings
from src.core.connection_manager import manager

router = APIRouter(
    prefix="/ws",
    tags=["WebSocket"]
)


@router.websocket("/posts/{post_id}")
async def post_websocket(websocket: WebSocket, post_id: str, token=Query(...)):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get('sub')

        if user_id is None:
            await websocket.close(code=1008)
            return
        
    except JWTError:
        await websocket.close(code=1008)
        return
    
    await manager.connect(websocket, post_id)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect(websocket, post_id)

@router.websocket("/communities/{community_id}")
async def community_websocket(websocket: WebSocket, community_id: str, token=Query(...)):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get('sub')

        if user_id is None:
            await websocket.close(code=1008)
            return
        
    except JWTError:
        await websocket.close(code=1008)
        return
    
    await manager.connect_community(websocket, community_id)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect_community(websocket, community_id)


@router.websocket("/notifications")
async def notifications_websocket(websocket: WebSocket, token: str = Query(...)):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get('sub')

        if user_id is None:
            await websocket.close(code=1008)
            return

    except JWTError:
        await websocket.close(code=1008)
        return

    await manager.connect_user(websocket, user_id)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await manager.disconnect_user(websocket, user_id)