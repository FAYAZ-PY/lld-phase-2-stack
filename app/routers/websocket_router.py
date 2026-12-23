import os
from typing import Optional
from uuid import UUID

import jwt
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status

from app.services.auth_service import JWT_ALGORITHM
from app.websocket.manager import ws_manager


router = APIRouter(tags=["WebSocket Real-Time Sync"])


def authenticate_websocket_token(token: str) -> Optional[dict[str, str]]:
    secret_key = os.environ.get("JWT_SECRET_KEY")
    if not secret_key:
        raise RuntimeError("JWT_SECRET_KEY environment variable must be set")

    try:
        payload = jwt.decode(token, secret_key, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None

    user_id = payload.get("sub")
    if not isinstance(user_id, str) or not user_id:
        return None
    return {"user_id": user_id}


@router.websocket("/ws/projects/{project_id}/board")
async def project_board_websocket_endpoint(
    websocket: WebSocket,
    project_id: UUID,
    token: str = Query(...),
) -> None:
    user_data = authenticate_websocket_token(token)
    if user_data is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws_manager.connect(project_id, websocket)
    client_disconnected = False
    try:
        await ws_manager.broadcast_to_room(
            project_id=project_id,
            message={
                "event": "USER_JOINED_BOARD",
                "project_id": str(project_id),
                "payload": {"user_id": user_data["user_id"]},
            },
            sender_socket=websocket,
        )
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        client_disconnected = True
    finally:
        await ws_manager.disconnect(project_id, websocket)
        if client_disconnected:
            await ws_manager.broadcast_to_room(
                project_id=project_id,
                message={
                    "event": "USER_LEFT_BOARD",
                    "project_id": str(project_id),
                    "payload": {"user_id": user_data["user_id"]},
                },
            )
