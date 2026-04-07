import asyncio
import logging
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        # room -> set of connected WebSocket clients
        self._rooms: dict[str, set[WebSocket]] = {}

    def _dump_rooms(self) -> None:
        """Log every room and its connected clients for debugging."""
        logger.info("── ROOM SNAPSHOT ──")
        for room, sockets in self._rooms.items():
            clients = [str(ws.client) for ws in sockets]
            logger.info(f"  {room}: {len(sockets)} client(s) → {clients}")
        if not self._rooms:
            logger.info("  (no rooms)")
        logger.info("── END SNAPSHOT ──")

    async def connect(self, room: str, ws: WebSocket) -> None:
        await ws.accept()
        self._rooms.setdefault(room, set()).add(ws)
        client = ws.client
        logger.info(f"WS connected: room={room}, client={client}, total={len(self._rooms[room])}")
        self._dump_rooms()

    def disconnect(self, room: str, ws: WebSocket) -> None:
        if room in self._rooms:
            self._rooms[room].discard(ws)
            client = ws.client
            logger.info(f"WS disconnected: room={room}, client={client}, remaining={len(self._rooms.get(room, set()))}")
            if not self._rooms[room]:
                del self._rooms[room]
            self._dump_rooms()

    async def broadcast(self, room: str, payload: dict) -> None:
        sockets = list(self._rooms.get(room, set()))
        if not sockets:
            return

        logger.info(f"WS broadcast: room={room}, recipients={len(sockets)}, type={payload.get('type')}")

        async def _safe_send(ws: WebSocket) -> None:
            try:
                await ws.send_json(payload)
            except Exception as e:
                logger.warning(f"WS send failed in room={room}: {e}")
                self.disconnect(room, ws)

        await asyncio.gather(*[_safe_send(ws) for ws in sockets])


# Module-level singleton — imported by consumers and router
manager = ConnectionManager()
