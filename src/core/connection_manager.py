
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.rooms: dict[str, set[WebSocket]] = {}
        self.community_rooms: dict[str, set[WebSocket]] = {}
        self.user_rooms: dict[str, set[WebSocket]] = {}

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

    async def connect_user(self, websocket: WebSocket, user_id: str) -> None:
        await websocket.accept()
        self.user_rooms.setdefault(user_id, set())
        self.user_rooms[user_id].add(websocket)

    async def disconnect_user(self, websocket: WebSocket, user_id: str) -> None:
        self.user_rooms.get(user_id, set()).discard(websocket)
        if user_id in self.user_rooms and not self.user_rooms[user_id]:
            del self.user_rooms[user_id]

    async def send_to_user(self, user_id: str, message: dict) -> None:
        if user_id not in self.user_rooms:
            return
        for connection in list(self.user_rooms[user_id]):
            try:
                await connection.send_json(message)
            except Exception:
                await self.disconnect_user(connection, user_id)


manager = ConnectionManager()
