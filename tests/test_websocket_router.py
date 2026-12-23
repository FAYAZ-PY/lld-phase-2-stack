import asyncio
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from uuid import UUID

import jwt
from fastapi import WebSocketDisconnect

from app.main import app
from app.services.auth_service import AuthService, JWT_ALGORITHM
from app.websocket.manager import ws_manager
from app.routers.websocket_router import project_board_websocket_endpoint


PROJECT_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
USER_ID = UUID("11111111-1111-1111-1111-111111111111")
JWT_SECRET = "test-jwt-secret-key-for-unit-tests"


class FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.close_code: int | None = None
        self.ready_event = asyncio.Event()
        self.disconnect_event = asyncio.Event()
        self.sent_text: list[str] = []

    async def accept(self) -> None:
        self.accepted = True

    async def close(self, code: int) -> None:
        self.close_code = code

    async def send_text(self, message: str) -> None:
        self.sent_text.append(message)

    async def receive_text(self) -> str:
        self.ready_event.set()
        await self.disconnect_event.wait()
        raise WebSocketDisconnect(code=1000)


class WebSocketAuthenticationTests(unittest.IsolatedAsyncioTestCase):
    async def test_removes_disconnected_socket_and_notifies_room_members(
        self,
    ) -> None:
        joining_socket = FakeWebSocket()
        peer_socket = FakeWebSocket()

        with patch.dict(os.environ, {"JWT_SECRET_KEY": JWT_SECRET}):
            token = AuthService.create_access_token(USER_ID, "Developer")
            await ws_manager.connect(PROJECT_ID, peer_socket)
            endpoint_task = asyncio.create_task(
                project_board_websocket_endpoint(
                    websocket=joining_socket,
                    project_id=PROJECT_ID,
                    token=token,
                )
            )

            try:
                await asyncio.wait_for(
                    joining_socket.ready_event.wait(),
                    timeout=1,
                )
                peer_socket.sent_text.clear()
                joining_socket.disconnect_event.set()
                await asyncio.wait_for(endpoint_task, timeout=1)

                received_events = [
                    json.loads(message) for message in peer_socket.sent_text
                ]
                self.assertEqual(len(received_events), 1)
                self.assertEqual(
                    received_events[0]["event"],
                    "USER_LEFT_BOARD",
                )
                self.assertEqual(
                    received_events[0]["payload"]["user_id"],
                    str(USER_ID),
                )
                self.assertNotIn(
                    joining_socket,
                    ws_manager._rooms.get(PROJECT_ID, set()),
                )
                self.assertIn(
                    peer_socket,
                    ws_manager._rooms.get(PROJECT_ID, set()),
                )
            finally:
                joining_socket.disconnect_event.set()
                await asyncio.wait_for(endpoint_task, timeout=1)
                await ws_manager.disconnect(PROJECT_ID, peer_socket)

    async def test_notifies_other_room_members_when_user_joins(self) -> None:
        joining_socket = FakeWebSocket()
        peer_socket = FakeWebSocket()

        with patch.dict(os.environ, {"JWT_SECRET_KEY": JWT_SECRET}):
            token = AuthService.create_access_token(USER_ID, "Developer")
            await ws_manager.connect(PROJECT_ID, peer_socket)
            endpoint_task = asyncio.create_task(
                project_board_websocket_endpoint(
                    websocket=joining_socket,
                    project_id=PROJECT_ID,
                    token=token,
                )
            )

            try:
                await asyncio.wait_for(
                    joining_socket.ready_event.wait(),
                    timeout=1,
                )

                received_events = [
                    json.loads(message) for message in peer_socket.sent_text
                ]
                self.assertEqual(len(received_events), 1)
                self.assertEqual(
                    received_events[0]["event"],
                    "USER_JOINED_BOARD",
                )
                self.assertEqual(
                    received_events[0]["payload"]["user_id"],
                    str(USER_ID),
                )
                self.assertEqual(joining_socket.sent_text, [])
            finally:
                joining_socket.disconnect_event.set()
                await asyncio.wait_for(endpoint_task, timeout=1)
                await ws_manager.disconnect(PROJECT_ID, peer_socket)

    async def test_rejects_handshake_without_token_query_parameter(self) -> None:
        path = f"/ws/projects/{PROJECT_ID}/board"
        sent_events: list[dict] = []

        async def receive() -> dict:
            return {"type": "websocket.connect"}

        async def send(message: dict) -> None:
            sent_events.append(message)

        scope = {
            "type": "websocket",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "scheme": "ws",
            "server": ("testserver", 80),
            "client": ("testclient", 12345),
            "root_path": "",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": b"",
            "headers": [(b"host", b"testserver")],
            "subprotocols": [],
            "state": {},
        }

        await app(scope, receive, send)

        self.assertNotIn(
            "websocket.accept",
            [event["type"] for event in sent_events],
        )
        close_events = [
            event for event in sent_events if event["type"] == "websocket.close"
        ]
        self.assertTrue(close_events)
        self.assertEqual(close_events[0]["code"], 1008)

    async def test_rejects_jwt_without_subject_without_registering_socket(
        self,
    ) -> None:
        token = jwt.encode(
            {"exp": datetime.now(timezone.utc) + timedelta(minutes=1)},
            JWT_SECRET,
            algorithm=JWT_ALGORITHM,
        )
        websocket = FakeWebSocket()

        with patch.dict(os.environ, {"JWT_SECRET_KEY": JWT_SECRET}):
            await project_board_websocket_endpoint(
                websocket=websocket,
                project_id=PROJECT_ID,
                token=token,
            )

        self.assertFalse(websocket.accepted)
        self.assertEqual(websocket.close_code, 1008)
        self.assertNotIn(
            websocket,
            ws_manager._rooms.get(PROJECT_ID, set()),
        )

    async def test_rejects_invalid_or_expired_jwt_without_registering_socket(
        self,
    ) -> None:
        expired_token = jwt.encode(
            {
                "sub": str(USER_ID),
                "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
            },
            JWT_SECRET,
            algorithm=JWT_ALGORITHM,
        )

        with patch.dict(os.environ, {"JWT_SECRET_KEY": JWT_SECRET}):
            for token in ("not-a-jwt", expired_token):
                with self.subTest(token=token):
                    websocket = FakeWebSocket()
                    await project_board_websocket_endpoint(
                        websocket=websocket,
                        project_id=PROJECT_ID,
                        token=token,
                    )

                    self.assertFalse(websocket.accepted)
                    self.assertEqual(websocket.close_code, 1008)
                    self.assertNotIn(
                        websocket,
                        ws_manager._rooms.get(PROJECT_ID, set()),
                    )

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
