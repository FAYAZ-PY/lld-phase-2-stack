import asyncio
import json
import logging
from uuid import UUID

from fastapi import WebSocket


logger = logging.getLogger("scrum_system.websocket")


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

    async def broadcast_to_room(
        self,
        project_id: UUID,
        message: dict,
        sender_socket: WebSocket | None = None,
    ) -> None:
        async with self._lock:
            sockets = list(self._rooms.get(project_id, set()))

        payload = json.dumps(message)
        stale_sockets = []
        for socket in sockets:
            if socket is sender_socket:
                continue
            try:
                await socket.send_text(payload)
            except Exception as error:
                logger.warning("Failed to send message over WebSocket: %s", error)
                stale_sockets.append(socket)

        if stale_sockets:
            async with self._lock:
                room = self._rooms.get(project_id)
                if room is not None:
                    room.difference_update(stale_sockets)
                    if not room:
                        del self._rooms[project_id]