import asyncio
from uuid import UUID

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self._rooms: dict[UUID, set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, project_id: UUID, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._rooms.setdefault(project_id, set()).add(websocket)

    async def disconnect(self, project_id: UUID, websocket: WebSocket) -> None:
        async with self._lock:
            room = self._rooms.get(project_id)
            if room is None:
                return

            room.discard(websocket)
            if not room:
                del self._rooms[project_id]


ws_manager = ConnectionManager()