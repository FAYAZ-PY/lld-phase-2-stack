import asyncio
import json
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

    async def test_keeps_connections_in_separate_project_rooms(self) -> None:
        first_project_id = UUID("11111111-1111-1111-1111-111111111111")
        second_project_id = UUID("22222222-2222-2222-2222-222222222222")
        first_websocket = Mock(spec=WebSocket)
        first_websocket.accept = AsyncMock()
        second_websocket = Mock(spec=WebSocket)
        second_websocket.accept = AsyncMock()
        manager = ConnectionManager()

        await manager.connect(first_project_id, first_websocket)
        await manager.connect(second_project_id, second_websocket)

        self.assertEqual(
            manager._rooms[first_project_id],
            {first_websocket},
        )
        self.assertEqual(
            manager._rooms[second_project_id],
            {second_websocket},
        )

    async def test_registers_multiple_connections_in_one_project_room(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        first_websocket = Mock(spec=WebSocket)
        first_websocket.accept = AsyncMock()
        second_websocket = Mock(spec=WebSocket)
        second_websocket.accept = AsyncMock()
        manager = ConnectionManager()

        await manager.connect(project_id, first_websocket)
        await manager.connect(project_id, second_websocket)

        self.assertEqual(
            manager._rooms[project_id],
            {first_websocket, second_websocket},
        )

    async def test_removes_disconnected_connection_from_project_room(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        disconnected_websocket = Mock(spec=WebSocket)
        disconnected_websocket.accept = AsyncMock()
        active_websocket = Mock(spec=WebSocket)
        active_websocket.accept = AsyncMock()
        manager = ConnectionManager()
        await manager.connect(project_id, disconnected_websocket)
        await manager.connect(project_id, active_websocket)

        await manager.disconnect(project_id, disconnected_websocket)

        self.assertEqual(
            manager._rooms[project_id],
            {active_websocket},
        )

    async def test_removes_project_room_after_last_connection_disconnects(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        websocket = Mock(spec=WebSocket)
        websocket.accept = AsyncMock()
        manager = ConnectionManager()
        await manager.connect(project_id, websocket)

        await manager.disconnect(project_id, websocket)

        self.assertNotIn(project_id, manager._rooms)

    async def test_repeated_disconnect_cleanup_keeps_registry_consistent(
        self,
    ) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        websocket = Mock(spec=WebSocket)
        websocket.accept = AsyncMock()
        manager = ConnectionManager()
        await manager.connect(project_id, websocket)
        await manager.disconnect(project_id, websocket)

        await manager.disconnect(project_id, websocket)

        self.assertEqual(manager._rooms, {})

    async def test_concurrent_connects_and_disconnects_preserve_room_membership(
        self,
    ) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        existing_sockets = [Mock(spec=WebSocket) for _ in range(10)]
        incoming_sockets = [Mock(spec=WebSocket) for _ in range(10)]
        for websocket in existing_sockets + incoming_sockets:
            websocket.accept = AsyncMock()

        manager = ConnectionManager()
        for websocket in existing_sockets:
            await manager.connect(project_id, websocket)

        operations = [
            manager.connect(project_id, websocket)
            for websocket in incoming_sockets
        ] + [
            manager.disconnect(project_id, websocket)
            for websocket in existing_sockets
        ]
        await asyncio.gather(*operations)

        self.assertEqual(
            manager._rooms[project_id],
            set(incoming_sockets),
        )


class ConnectionManagerBroadcastTests(unittest.IsolatedAsyncioTestCase):
    async def test_broadcasts_json_text_to_every_client_in_project_room(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        first_socket = Mock(spec=WebSocket)
        first_socket.accept = AsyncMock()
        first_socket.send_text = AsyncMock()
        second_socket = Mock(spec=WebSocket)
        second_socket.accept = AsyncMock()
        second_socket.send_text = AsyncMock()
        manager = ConnectionManager()
        message = {
            "event": "WORK_ITEM_MOVED",
            "project_id": str(project_id),
            "payload": {"work_item_id": "work-item-1"},
        }

        await manager.connect(project_id, first_socket)
        await manager.connect(project_id, second_socket)
        await manager.broadcast_to_room(project_id, message)

        first_socket.send_text.assert_awaited_once()
        second_socket.send_text.assert_awaited_once()
        self.assertEqual(
            json.loads(first_socket.send_text.await_args.args[0]),
            message,
        )
        self.assertEqual(
            json.loads(second_socket.send_text.await_args.args[0]),
            message,
        )

    async def test_excludes_originating_socket_from_broadcast(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        sender_socket = Mock(spec=WebSocket)
        sender_socket.accept = AsyncMock()
        sender_socket.send_text = AsyncMock()
        peer_socket = Mock(spec=WebSocket)
        peer_socket.accept = AsyncMock()
        peer_socket.send_text = AsyncMock()
        manager = ConnectionManager()
        message = {"event": "WORK_ITEM_MOVED", "payload": {}}

        await manager.connect(project_id, sender_socket)
        await manager.connect(project_id, peer_socket)
        await manager.broadcast_to_room(
            project_id,
            message,
            sender_socket=sender_socket,
        )

        sender_socket.send_text.assert_not_awaited()
        peer_socket.send_text.assert_awaited_once()
        self.assertEqual(
            json.loads(peer_socket.send_text.await_args.args[0]),
            message,
        )

    async def test_broadcasts_only_to_the_requested_project_room(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        other_project_id = UUID("22222222-2222-2222-2222-222222222222")
        project_socket = Mock(spec=WebSocket)
        project_socket.accept = AsyncMock()
        project_socket.send_text = AsyncMock()
        other_project_socket = Mock(spec=WebSocket)
        other_project_socket.accept = AsyncMock()
        other_project_socket.send_text = AsyncMock()
        manager = ConnectionManager()
        message = {"event": "WORK_ITEM_MOVED", "payload": {}}

        await manager.connect(project_id, project_socket)
        await manager.connect(other_project_id, other_project_socket)
        await manager.broadcast_to_room(project_id, message)

        project_socket.send_text.assert_awaited_once()
        self.assertEqual(
            json.loads(project_socket.send_text.await_args.args[0]),
            message,
        )
        other_project_socket.send_text.assert_not_awaited()

    async def test_broadcast_to_empty_room_completes_without_sending(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        manager = ConnectionManager()
        message = {"event": "WORK_ITEM_MOVED", "payload": {}}

        result = await manager.broadcast_to_room(project_id, message)

        self.assertIsNone(result)
        self.assertEqual(manager._rooms, {})

    async def test_removes_failed_socket_and_continues_broadcasting(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        failed_socket = Mock(spec=WebSocket)
        failed_socket.accept = AsyncMock()
        failed_socket.send_text = AsyncMock(
            side_effect=RuntimeError("socket is closed")
        )
        healthy_socket = Mock(spec=WebSocket)
        healthy_socket.accept = AsyncMock()
        healthy_socket.send_text = AsyncMock()
        manager = ConnectionManager()
        message = {"event": "WORK_ITEM_MOVED", "payload": {}}

        await manager.connect(project_id, failed_socket)
        await manager.connect(project_id, healthy_socket)
        await manager.broadcast_to_room(project_id, message)

        failed_socket.send_text.assert_awaited_once()
        healthy_socket.send_text.assert_awaited_once()
        self.assertNotIn(failed_socket, manager._rooms[project_id])
        self.assertIn(healthy_socket, manager._rooms[project_id])

    async def test_removes_room_when_its_only_socket_fails(self) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        failed_socket = Mock(spec=WebSocket)
        failed_socket.accept = AsyncMock()
        failed_socket.send_text = AsyncMock(
            side_effect=RuntimeError("socket is closed")
        )
        manager = ConnectionManager()
        message = {"event": "WORK_ITEM_MOVED", "payload": {}}

        await manager.connect(project_id, failed_socket)
        await manager.broadcast_to_room(project_id, message)

        failed_socket.send_text.assert_awaited_once()
        self.assertNotIn(project_id, manager._rooms)