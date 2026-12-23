import unittest
from unittest.mock import AsyncMock, Mock
from uuid import UUID

from fastapi import WebSocket

from app.websocket.manager import ConnectionManager


class ConnectionManagerConnectTests(unittest.IsolatedAsyncioTestCase):
    async def test_accepts_and_registers_websocket_in_project_room(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        websocket = Mock(spec=WebSocket)
        websocket.accept = AsyncMock()
        manager = ConnectionManager()

        await manager.connect(project_id, websocket)

        websocket.accept.assert_awaited_once_with()
        self.assertIn(project_id, manager._rooms)
        self.assertIn(websocket, manager._rooms[project_id])
