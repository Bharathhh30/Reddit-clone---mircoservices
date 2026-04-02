import logging
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        # room -> set of connected WebSocket clients
        self._rooms: dict[str, set[WebSocket]] = {}

    async def connect(self, room: str, ws: WebSocket) -> None:
        await ws.accept()
        self._rooms.setdefault(room, set()).add(ws)
        logger.info(f"WS connected: room={room}, total={len(self._rooms[room])}")

    def disconnect(self, room: str, ws: WebSocket) -> None:
        if room in self._rooms:
            self._rooms[room].discard(ws)
            if not self._rooms[room]:
                del self._rooms[room]

    async def broadcast(self, room: str, payload: dict) -> None:
        sockets = list(self._rooms.get(room, set()))
        if not sockets:
            return
        for ws in sockets:
            try:
                await ws.send_json(payload)
            except Exception:
                self.disconnect(room, ws)


# Module-level singleton — imported by consumers and router
manager = ConnectionManager()
