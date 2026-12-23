import asyncio
import os
import unittest
from unittest.mock import patch
from uuid import UUID

from fastapi import WebSocketDisconnect

from app.main import app
from app.services.auth_service import AuthService
from app.websocket.manager import ws_manager
from app.routers.websocket_router import project_board_websocket_endpoint


PROJECT_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
USER_ID = UUID("11111111-1111-1111-1111-111111111111")
JWT_SECRET = "test-jwt-secret-key-for-unit-tests"


class FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.ready_event = asyncio.Event()
        self.disconnect_event = asyncio.Event()

    async def accept(self) -> None:
        self.accepted = True

    async def receive_text(self) -> str:
        self.ready_event.set()
        await self.disconnect_event.wait()
        raise WebSocketDisconnect(code=1000)


class WebSocketAuthenticationTests(unittest.IsolatedAsyncioTestCase):
    async def test_accepts_valid_jwt_and_registers_socket_in_project_room(
        self,
    ) -> None:
        websocket = FakeWebSocket()
        self.assertTrue(
            any(
                route.path == "/ws/projects/{project_id}/board"
                for route in app.routes
            )
        )

        with patch.dict(os.environ, {"JWT_SECRET_KEY": JWT_SECRET}):
            token = AuthService.create_access_token(USER_ID, "Developer")
            endpoint_task = asyncio.create_task(
                project_board_websocket_endpoint(
                    websocket=websocket,
                    project_id=PROJECT_ID,
                    token=token,
                )
            )

            try:
                await asyncio.wait_for(websocket.ready_event.wait(), timeout=1)

                self.assertTrue(websocket.accepted)
                self.assertIn(
                    websocket,
                    ws_manager._rooms.get(PROJECT_ID, set()),
                )
            finally:
                websocket.disconnect_event.set()
                await asyncio.wait_for(endpoint_task, timeout=1)
