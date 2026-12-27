# P3-04 - Separate file, 03 ni touch cheyaledu
import json
from datetime import datetime, timezone
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

class EventManager:
    def __init__(self):
        self.active: Dict[str, Set[WebSocket]] = {}
    async def connect(self, project_id: str, ws: WebSocket):
        await ws.accept()
        self.active.setdefault(project_id, set()).add(ws)
    def disconnect(self, project_id: str, ws: WebSocket):
        if project_id in self.active:
            self.active[project_id].discard(ws)
            if not self.active[project_id]:
                del self.active[project_id]
    async def broadcast_to_others(self, project_id: str, msg: dict, sender: WebSocket):
        for ws in list(self.active.get(project_id, [])):
            if ws != sender:
                try: await ws.send_json(msg)
                except: pass

event_manager = EventManager()

def make_envelope(t: str, pid: str, payload: dict, user: str = "server"):
    return {"type": t, "project_id": pid, "payload": payload,
            "user": user, "timestamp": datetime.now(timezone.utc).isoformat()}

@router.websocket("/ws/board/{project_id}/events")
async def board_events_ws(ws: WebSocket, project_id: str):
    await event_manager.connect(project_id, ws)
    try:
        while True:
            text = await ws.receive_text()
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                await ws.send_json(make_envelope("ERROR_EVENT", project_id,
                    {"error": "Invalid JSON format", "message": "JSON format is invalid"}))
                continue
            etype = data.get("type")
            payload = data.get("payload", {})
            user = data.get("user", "anonymous")
            if etype == "PING":
                await ws.send_json(make_envelope("PONG", project_id, {"message": "pong"}, user))
                continue
            if etype == "WORK_ITEM_MOVED":
                req = ["work_item_id","previous_status","new_status","new_position","updating_user"]
                miss = [f for f in req if f not in payload]
                if miss:
                    await ws.send_json(make_envelope("ERROR_EVENT", project_id, {"error": f"Missing fields: {miss}"}))
                    continue
            if etype == "WORK_ITEM_UPDATED":
                payload["timestamp"] = datetime.now(timezone.utc).isoformat()
            if etype == "WORK_ITEM_CREATED":
                req = ["work_item","sprint_id","creating_user"]
                miss = [f for f in req if f not in payload]
                if miss:
                    await ws.send_json(make_envelope("ERROR_EVENT", project_id, {"error": f"Missing fields: {miss}"}))
                    continue
            await event_manager.broadcast_to_others(project_id, make_envelope(etype, project_id, payload, user), ws)
    except WebSocketDisconnect:
        event_manager.disconnect(project_id, ws)