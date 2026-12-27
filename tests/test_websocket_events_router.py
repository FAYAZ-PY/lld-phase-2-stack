from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_ping_pong():
    with client.websocket_connect("/ws/board/proj-1/events") as ws:
        ws.send_text('{"type":"PING","payload":{},"user":"fayaz"}')
        data = ws.receive_json()
        assert data["type"] == "PONG"

def test_relay_to_others_not_sender():
    with client.websocket_connect("/ws/board/proj-1/events") as ws1:
        with client.websocket_connect("/ws/board/proj-1/events") as ws2:
            ws1.send_text('{"type":"WORK_ITEM_MOVED","payload":{"work_item_id":"1","previous_status":"TODO","new_status":"DOING","new_position":1,"updating_user":"fayaz"},"user":"fayaz"}')
            data = ws2.receive_json()
            assert data["type"] == "WORK_ITEM_MOVED"
            assert data["payload"]["work_item_id"] == "1"

def test_malformed_json():
    with client.websocket_connect("/ws/board/proj-1/events") as ws:
        ws.send_text('not-json')
        data = ws.receive_json()
        assert data["type"] == "ERROR_EVENT"
        assert "Invalid JSON" in data["payload"]["error"]
        # Connection inka undali
        ws.send_text('{"type":"PING","payload":{},"user":"fayaz"}')
        assert ws.receive_json()["type"] == "PONG"

def test_work_item_created():
    with client.websocket_connect("/ws/board/proj-1/events") as ws1:
        with client.websocket_connect("/ws/board/proj-1/events") as ws2:
            ws1.send_text('{"type":"WORK_ITEM_CREATED","payload":{"work_item":{"id":"1"},"sprint_id":"s1","creating_user":"fayaz"},"user":"fayaz"}')
            data = ws2.receive_json()
            assert data["type"] == "WORK_ITEM_CREATED"
            assert data["payload"]["sprint_id"] == "s1"

def test_work_item_updated_has_timestamp():
    with client.websocket_connect("/ws/board/proj-1/events") as ws1:
        with client.websocket_connect("/ws/board/proj-1/events") as ws2:
            ws1.send_text('{"type":"WORK_ITEM_UPDATED","payload":{"work_item_id":"1","updated_fields":{"title":"new"},"updating_user":"fayaz"},"user":"fayaz"}')
            data = ws2.receive_json()
            assert "timestamp" in data["payload"]