import asyncio
import json
import os
import unittest
from unittest.mock import patch
from uuid import UUID

from fastapi import WebSocketDisconnect

from app.main import app
from app.services.auth_service import AuthService
from app.routers.websocket_router import project_board_websocket_endpoint
from app.websocket.manager import ws_manager


PROJECT_ID = UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
USER_ID = UUID("11111111-1111-1111-1111-111111111111")
JWT_SECRET = "test-jwt-secret-key-for-unit-tests"


class FakeWebSocket:
    def __init__(self) -> None:
        self.accepted = False
        self.sent_text: list[str] = []
        self.inbound_messages: asyncio.Queue[str | None] = asyncio.Queue()
        self.receive_started = asyncio.Event()
        self.message_sent = asyncio.Event()

    async def accept(self) -> None:
        self.accepted = True

    async def close(self, code: int) -> None:
        raise AssertionError(f"Unexpected WebSocket close: {code}")

    async def send_text(self, message: str) -> None:
        self.sent_text.append(message)
        self.message_sent.set()

    async def receive_text(self) -> str:
        self.receive_started.set()
        message = await self.inbound_messages.get()
        if message is None:
            raise WebSocketDisconnect(code=1000)
        return message


class WebSocketEventRelayTests(unittest.IsolatedAsyncioTestCase):
    async def test_relays_client_event_to_same_project_peers_only(self) -> None:
        sender = FakeWebSocket()
        peer = FakeWebSocket()
        other_project_peer = FakeWebSocket()
        other_project_id = UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        message = {
            "event": "WORK_ITEM_MOVED",
            "project_id": str(PROJECT_ID),
            "payload": {
                "work_item_id": "33333333-3333-3333-3333-333333333333",
                "previous_status": "TO_DO",
                "new_status": "IN_PROGRESS",
                "new_position": 1,
                "updated_by": str(USER_ID),
            },
        }

        with patch.dict(os.environ, {"JWT_SECRET_KEY": JWT_SECRET}):
            token = AuthService.create_access_token(USER_ID, "Developer")
            await ws_manager.connect(PROJECT_ID, peer)
            await ws_manager.connect(other_project_id, other_project_peer)
            endpoint_task = asyncio.create_task(
                project_board_websocket_endpoint(
                    websocket=sender,
                    project_id=PROJECT_ID,
                    token=token,
                )
            )

            try:
                await asyncio.wait_for(sender.receive_started.wait(), timeout=1)
                peer.sent_text.clear()
                peer.message_sent.clear()

                await sender.inbound_messages.put(json.dumps(message))
                await asyncio.wait_for(peer.message_sent.wait(), timeout=1)

                self.assertEqual(
                    [json.loads(payload) for payload in peer.sent_text],
                    [message],
                )
                self.assertEqual(other_project_peer.sent_text, [])
                self.assertEqual(sender.sent_text, [])
                self.assertTrue(
                    any(
                        getattr(route, "path", None)
                        == "/ws/projects/{project_id}/board"
                        for route in app.routes
                    )
                )
            finally:
                await sender.inbound_messages.put(None)
                await asyncio.wait_for(endpoint_task, timeout=1)
                await ws_manager.disconnect(PROJECT_ID, peer)
                await ws_manager.disconnect(other_project_id, other_project_peer)