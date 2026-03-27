
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.rooms: dict[str, set[WebSocket]] = {}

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


manager = ConnectionManager()