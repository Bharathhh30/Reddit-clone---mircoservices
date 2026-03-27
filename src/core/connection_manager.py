
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.rooms: dict[str, set[WebSocket]] = {}
        self.community_rooms: dict[str, set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, post_id: str) -> None:
        await websocket.accept()
        self.rooms.setdefault(post_id, set())
        self.rooms[post_id].add(websocket)

    async def disconnect(self, websocket: WebSocket, post_id: str) -> None:
        self.rooms[post_id].discard(websocket)

        if not self.rooms[post_id]:
            del self.rooms[post_id]

    async def broadcast(self, post_id: str, message: dict) -> None:
        if post_id not in self.rooms:
            return 
        
        room = self.rooms[post_id]
        room = list(room)
        for connection in room:
            try:
                await connection.send_json(message)
            except Exception:
                await self.disconnect(connection, post_id)

    async def connect_community(self, websocket: WebSocket, community_id: str) -> None:
        await websocket.accept()
        self.community_rooms.setdefault(community_id, set())
        self.community_rooms[community_id].add(websocket)

    async def disconnect_community(self, websocket: WebSocket, community_id: str) -> None:
        self.community_rooms[community_id].discard(websocket)

        if not self.community_rooms[community_id]:
            del self.community_rooms[community_id]

    async def broadcast_community(self, community_id: str, message: dict) -> None:
        if community_id not in self.community_rooms:
            return 
        
        room = self.community_rooms[community_id]
        room = list(room)
        for connection in room:
            try:
                await connection.send_json(message)
            except Exception:
                await self.disconnect_community(connection, community_id)

manager = ConnectionManager()
