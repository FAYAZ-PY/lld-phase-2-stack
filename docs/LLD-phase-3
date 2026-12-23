Low-Level Design Specification: Phase 3 — WebSocket Connection Hub & React UI Wiring
1. Architectural Scope & Real-Time Protocol Specification
Real-time collaboration is a cornerstone capability of modern agile management platforms such as Jira, Azure DevOps, and GitHub Projects. In Phase 3 of the Scrum Work Item Management System, the platform introduces instantaneous multi-user board synchronization. When a developer moves a User Story, Task, or Bug across Kanban/Scrum columns, all team members currently viewing the same project board must see the update reflected within 200 milliseconds without manually refreshing their browser.
To achieve low-latency bi-directional messaging while operating strictly within the AWS Free Tier (single EC2 micro instance hosting a Python FastAPI application server), the system avoids third-party managed WebSocket SaaS dependencies. Instead, it utilizes FastAPI's native ASGI WebSocket protocol implementation paired with an in-memory Pub/Sub connection manager.
1.1 WebSocket Connection Lifecycle
The connection lifecycle transitions through five distinct phases:
Authentication & Handshake: The client initiates an HTTP GET request with an Upgrade: websocket header to ws://<domain>/ws/projects/{project_id}/board?token=<JWT_TOKEN>. The server authenticates the JWT query parameter before accepting the connection.
Room Registration: Upon successful token validation, the server assigns the WebSocket instance to an in-memory room keyed by project_id.
Active Bi-Directional Streaming: The server listens for client events while broadcasting project-level state changes to all connected sockets in the room.
Heartbeat Maintenance: The server and client exchange periodic Ping/Pong frames every 30 seconds to prevent aggressive middlebox connection termination (e.g., NGINX reverse proxy timeouts).
Clean Disconnect: When a user leaves the board or closes their browser, the server catches the disconnect event, removes the socket from the room registry, and closes the socket cleanly without leaking memory.
1.2 Real-Time Event Envelope & JSON Schemas
All messages exchanged over WebSocket channels adhere to a standardized JSON event envelope structure:
Event Type
Direction
Trigger / Purpose
Payload Key Attributes
WORK_ITEM_MOVED
Client -> Server -> Broadcast
User drags a work item card to a new column/status.
work_item_id, previous_status, new_status, new_position, updated_by
WORK_ITEM_UPDATED
Server -> Broadcast
Attributes like assignee, priority, or title changed.
work_item_id, updated_fields, updated_by, timestamp
WORK_ITEM_CREATED
Server -> Broadcast
A new Epic, Story, Task, or Bug is added to the board.
work_item, sprint_id, created_by
USER_JOINED_BOARD
Server -> Broadcast
A teammate opens the active board session.
user_id, full_name, avatar_url
ERROR_EVENT
Server -> Client
Validation failure or unauthorized action attempt.
error_code, message, original_event_id
JSON Schema: WORK_ITEM_MOVED Broadcast Frame
{
  "event": "WORK_ITEM_MOVED",
  "project_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "payload": {
    "work_item_id": "a4f891b2-2e11-4f81-a901-81f12e8b0012",
    "previous_status": "IN_PROGRESS",
    "new_status": "DONE",
    "new_position": 2,
    "updated_by": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
    "timestamp": "2026-12-21T03:45:00Z"
  }
}
2. Python FastAPI Connection Manager Architecture
The ConnectionManager class serves as the central backend hub for managing WebSocket connections. It isolates active connections into project rooms, ensures thread-safe connection mapping using asyncio.Lock, and handles broadcast errors gracefully.
2.1 File Location: app/websocket/manager.py
import logging
import json
from typing import Dict, Set, Optional
from uuid import UUID
from fastapi import WebSocket, status
import asyncio

logger = logging.getLogger("scrum_system.websocket")

class ConnectionManager:
    """
    In-memory WebSocket Connection Manager.
    Groups active client WebSocket connections by project_id to broadcast
    real-time Scrum board updates to relevant team members.
    """
    def __init__(self):
        # Room mapping: project_id -> Set of active WebSocket instances
        self._rooms: Dict[UUID, Set[WebSocket]] = {}
        # Lock to ensure thread-safe manipulation of rooms dictionary in async context
        self._lock = asyncio.Lock()

    async def connect(self, project_id: UUID, websocket: WebSocket) -> None:
        """Accepts the WebSocket connection and registers it under the project room."""
        await websocket.accept()
        async with self._lock:
            if project_id not in self._rooms:
                self._rooms[project_id] = set()
            self._rooms[project_id].add(websocket)
            client_host = websocket.client.host if websocket.client else "unknown"
            logger.info(f"WebSocket connected: {client_host} added to room {project_id}. Total clients in room: {len(self._rooms[project_id])}")

    async def disconnect(self, project_id: UUID, websocket: WebSocket) -> None:
        """Removes a disconnected WebSocket from the project room."""
        async with self._lock:
            if project_id in self._rooms:
                self._rooms[project_id].discard(websocket)
                logger.info(f"WebSocket disconnected from room {project_id}. Remaining clients: {len(self._rooms[project_id])}")
                if not self._rooms[project_id]:
                    del self._rooms[project_id]
                    logger.info(f"Room {project_id} cleaned up as it has no active connections.")

    async def broadcast_to_room(
        self, 
        project_id: UUID, 
        message: dict, 
        sender_socket: Optional[WebSocket] = None
    ) -> None:
        """
        Broadcasts a JSON message to all active WebSockets in a project room.
        Optionally excludes the sender_socket if the sender handled local state optimistically.
        """
        async with self._lock:
            sockets = list(self._rooms.get(project_id, set()))

        if not sockets:
            return

        payload_str = json.dumps(message)
        stale_sockets = []

        for socket in sockets:
            if socket == sender_socket:
                continue
            try:
                await socket.send_text(payload_str)
            except Exception as e:
                logger.warning(f"Failed to send message over socket: {e}")
                stale_sockets.append(socket)

        # Cleanup any dead sockets discovered during broadcast
        if stale_sockets:
            async with self._lock:
                for dead_socket in stale_sockets:
                    if project_id in self._rooms:
                        self._rooms[project_id].discard(dead_socket)

# Global Singleton Instance for Dependency Injection
ws_manager = ConnectionManager()
3. FastAPI WebSocket Router Implementation
The WebSocket router handles HTTP connection upgrades, verifies JWT authentication tokens passed in the URL query string, extracts user identity, and delegates socket lifecycle events to ConnectionManager.
3.1 File Location: app/routers/websocket_router.py
import logging
import json
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from jose import JWTError, jwt

from app.config import settings
from app.websocket.manager import ws_manager

logger = logging.getLogger("scrum_system.websocket_router")
router = APIRouter(tags=["WebSocket Real-Time Sync"])

def authenticate_websocket_token(token: str) -> Optional[dict]:
    """Decodes and validates JWT token for WebSocket connection requests."""
    try:
        payload = jwt.decode(
            token, 
            settings.SECRET_KEY, 
            algorithms=[settings.ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            return None
        return {"user_id": user_id, "email": payload.get("email")}
    except JWTError:
        return None

@router.websocket("/ws/projects/{project_id}/board")
async def project_board_websocket_endpoint(
    websocket: WebSocket,
    project_id: UUID,
    token: str = Query(...)
):
    """
    WebSocket endpoint for real-time Scrum board collaboration.
    Requires token in query parameter (e.g., /ws/projects/<uuid>/board?token=<jwt>).
    """
    user_data = authenticate_websocket_token(token)
    if not user_data:
        # Close connection immediately with Policy Violation code
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await ws_manager.connect(project_id, websocket)

    # Broadcast user join notification to team members
    await ws_manager.broadcast_to_room(
        project_id=project_id,
        message={
            "event": "USER_JOINED_BOARD",
            "project_id": str(project_id),
            "payload": {
                "user_id": user_data["user_id"],
                "email": user_data["email"]
            }
        },
        sender_socket=websocket
    )

    try:
        while True:
            # Maintain persistent connection and receive messages from client
            data_text = await websocket.receive_text()
            try:
                data = json.loads(data_text)
                event_type = data.get("event")

                # Handle client-initiated ping to keep connection alive
                if event_type == "PING":
                    await websocket.send_text(json.dumps({"event": "PONG"}))
                    continue

                # Broadcast client events (e.g. WORK_ITEM_MOVED) to peer sockets in the room
                await ws_manager.broadcast_to_room(
                    project_id=project_id,
                    message=data,
                    sender_socket=websocket
                )

            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "event": "ERROR_EVENT",
                    "payload": {"message": "Invalid JSON payload format."}
                }))

    except WebSocketDisconnect:
        await ws_manager.disconnect(project_id, websocket)
        await ws_manager.broadcast_to_room(
            project_id=project_id,
            message={
                "event": "USER_LEFT_BOARD",
                "project_id": str(project_id),
                "payload": {"user_id": user_data["user_id"]}
            }
        )
4. Frontend Real-Time State & Custom Hook
The frontend React application requires a robust custom hook (useWebSocket) to manage WebSocket connection lifecycles, handle automatic reconnections with exponential backoff, process incoming events, and support optimistic UI rendering with rollback support.
4.1 Connection State Machine
[ CLOSED ] ────(Init Hook)────> [ CONNECTING ] ────(On Open)────> [ CONNECTED ]
    ▲                                │                                  │
    │                        (Handshake Fail)                   (Socket Drop)
    │                                ▼                                  ▼
[ MAX RETRIES EXCEEDED ] <─── [ RECONNECTING ] <────────────────────────┘
                              (Exponential Backoff: 1s, 2s, 4s...)
4.2 File Location: src/hooks/useWebSocket.ts
import { useEffect, useRef, useState, useCallback } from 'react';

export type ConnectionStatus = 'CONNECTING' | 'CONNECTED' | 'RECONNECTING' | 'CLOSED';

export interface WebSocketMessage<T = any> {
  event: string;
  project_id: string;
  payload: T;
}

interface UseWebSocketOptions {
  projectId: string;
  token: string | null;
  onMessageReceived?: (message: WebSocketMessage) => void;
  maxReconnectAttempts?: number;
}

export const useWebSocket = ({
  projectId,
  token,
  onMessageReceived,
  maxReconnectAttempts = 5
}: UseWebSocketOptions) => {
  const [status, setStatus] = useState<ConnectionStatus>('CLOSED');
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectCountRef = useRef<number>(0);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  const connect = useCallback(() => {
    if (!token || !projectId) return;

    setStatus(prev => (prev === 'CLOSED' ? 'CONNECTING' : 'RECONNECTING'));
    const wsUrl = `${import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000'}/ws/projects/${projectId}/board?token=${token}`;

    const socket = new WebSocket(wsUrl);
    socketRef.current = socket;

    socket.onopen = () => {
      setStatus('CONNECTED');
      reconnectCountRef.current = 0;
      console.log(`[WebSocket] Connected to project board: ${projectId}`);
    };

    socket.onmessage = (event) => {
      try {
        const message: WebSocketMessage = JSON.parse(event.data);
        if (message.event === 'PONG') return;
        if (onMessageReceived) {
          onMessageReceived(message);
        }
      } catch (err) {
        console.error('[WebSocket] Failed to parse message payload:', err);
      }
    };

    socket.onerror = (error) => {
      console.error('[WebSocket] Socket error observed:', error);
    };

    socket.onclose = (event) => {
      console.warn(`[WebSocket] Connection closed (Code: ${event.code})`);
      socketRef.current = null;

      // Handle normal closure vs connection drop
      if (event.code !== 1000 && reconnectCountRef.current < maxReconnectAttempts) {
        setStatus('RECONNECTING');
        const timeoutMs = Math.min(1000 * Math.pow(2, reconnectCountRef.current), 30000);
        console.log(`[WebSocket] Scheduling reconnect in ${timeoutMs}ms (Attempt ${reconnectCountRef.current + 1})`);

        reconnectTimeoutRef.current = setTimeout(() => {
          reconnectCountRef.current += 1;
          connect();
        }, timeoutMs);
      } else {
        setStatus('CLOSED');
      }
    };
  }, [projectId, token, onMessageReceived, maxReconnectAttempts]);

  useEffect(() => {
    connect();

    // Heartbeat ping interval (every 30 seconds)
    const pingInterval = setInterval(() => {
      if (socketRef.current?.readyState === WebSocket.OPEN) {
        socketRef.current.send(JSON.stringify({ event: 'PING' }));
      }
    }, 30000);

    return () => {
      clearInterval(pingInterval);
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
      if (socketRef.current) {
        socketRef.current.close(1000, 'Component unmounted');
      }
    };
  }, [connect]);

  const sendMessage = useCallback((event: string, payload: any) => {
    if (socketRef.current?.readyState === WebSocket.OPEN) {
      const message: WebSocketMessage = {
        event,
        project_id: projectId,
        payload
      };
      socketRef.current.send(JSON.stringify(message));
    } else {
      console.error('[WebSocket] Cannot send message; socket is not OPEN.');
    }
  }, [projectId]);

  return { status, sendMessage };
};
5. React Drag-and-Drop Board Component Wiring
The React frontend utilizes hello-pangea/dnd (the actively maintained fork of react-beautiful-dnd) to implement smooth, accessible drag-and-drop Scrum boards.
When a user drags a card:
Optimistic Update: The client immediately moves the card in local React state so the UI responds instantly without lag.
REST API Persist: The client dispatches a PATCH /api/v1/work-items/{id} request to update database state permanently.
WebSocket Broadcast: The client sends a WORK_ITEM_MOVED frame via WebSocket so peer browsers sync immediately.
Rollback on Error: If the REST API fails (e.g., due to workflow constraint violations or network drop), the client rolls back local React state to the original column and alerts the user.
5.1 File Location: src/components/ScrumBoard.tsx
import React, { useState, useCallback } from 'react';
import { DragDropContext, Droppable, Draggable, DropResult } from '@hello-pangea/dnd';
import axios from 'axios';
import { useWebSocket, WebSocketMessage } from '../hooks/useWebSocket';

export interface WorkItem {
  id: string;
  ticket_key: string;
  title: string;
  status: 'TO_DO' | 'IN_PROGRESS' | 'REVIEW' | 'DONE';
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';
  story_points: number | null;
}

interface ScrumBoardProps {
  projectId: string;
  token: string;
  initialItems: WorkItem[];
}

const COLUMNS: { id: WorkItem['status']; title: string }[] = [
  { id: 'TO_DO', title: 'To Do' },
  { id: 'IN_PROGRESS', title: 'In Progress' },
  { id: 'REVIEW', title: 'In Review' },
  { id: 'DONE', title: 'Done' }
];

export const ScrumBoard: React.FC<ScrumBoardProps> = ({ projectId, token, initialItems }) => {
  const [items, setItems] = useState<WorkItem[]>(initialItems);

  // Handle incoming real-time updates from peer team members
  const handleWebSocketMessage = useCallback((message: WebSocketMessage) => {
    if (message.event === 'WORK_ITEM_MOVED') {
      const { work_item_id, new_status } = message.payload;
      setItems(prevItems =>
        prevItems.map(item =>
          item.id === work_item_id ? { ...item, status: new_status } : item
        )
      );
    }
  }, []);

  const { status: wsStatus, sendMessage } = useWebSocket({
    projectId,
    token,
    onMessageReceived: handleWebSocketMessage
  });

  const onDragEnd = async (result: DropResult) => {
    const { destination, source, draggableId } = result;

    if (!destination) return;
    if (destination.droppableId === source.droppableId && destination.index === source.index) return;

    const previousStatus = source.droppableId as WorkItem['status'];
    const newStatus = destination.droppableId as WorkItem['status'];

    // Step 1: Optimistic Local State Update
    setItems(prevItems =>
      prevItems.map(item =>
        item.id === draggableId ? { ...item, status: newStatus } : item
      )
    );

    // Step 2: Broadcast Event via WebSocket to Peer Team Members
    sendMessage('WORK_ITEM_MOVED', {
      work_item_id: draggableId,
      previous_status: previousStatus,
      new_status: newStatus,
      new_position: destination.index
    });

    // Step 3: Persist via REST API & Rollback if Server Rejects Transition
    try {
      await axios.patch(
        `/api/v1/work-items/${draggableId}`,
        { status: newStatus },
        { headers: { Authorization: `Bearer ${token}` } }
      );
    } catch (error) {
      console.error('Failed to persist state transition; rolling back UI state.', error);
      // Revert optimistic update
      setItems(prevItems =>
        prevItems.map(item =>
          item.id === draggableId ? { ...item, status: previousStatus } : item
        )
      );
      alert('Failed to update work item status. State has been reverted.');
    }
  };

  return (
    <div className="flex flex-col h-full w-full p-4 bg-gray-50">
      {/* Real-time Connection Status Indicator */}
      <div className="flex items-center justify-between mb-4 pb-2 border-b">
        <h1 className="text-xl font-bold text-gray-800">Scrum Board</h1>
        <div className="flex items-center gap-2">
          <span className={`h-3 w-3 rounded-full ${wsStatus === 'CONNECTED' ? 'bg-green-500' : wsStatus === 'RECONNECTING' ? 'bg-yellow-500' : 'bg-red-500'}`} />
          <span className="text-xs font-medium text-gray-600">Real-Time Sync: {wsStatus}</span>
        </div>
      </div>

      {/* Drag and Drop Columns */}
      <DragDropContext onDragEnd={onDragEnd}>
        <div className="grid grid-cols-4 gap-4 h-full">
          {COLUMNS.map(column => (
            <div key={column.id} className="flex flex-col bg-gray-200/60 rounded-lg p-3">
              <h2 className="font-semibold text-sm text-gray-700 mb-3 uppercase tracking-wider">{column.title}</h2>
              <Droppable droppableId={column.id}>
                {(provided, snapshot) => (
                  <div
                    ref={provided.innerRef}
                    {...provided.droppableProps}
                    className={`flex-1 rounded-md transition-colors ${snapshot.isDraggingOver ? 'bg-blue-100/50' : ''}`}
                  >
                    {items
                      .filter(item => item.status === column.id)
                      .map((item, index) => (
                        <Draggable key={item.id} draggableId={item.id} index={index}>
                          {(providedDraggable, snapshotDraggable) => (
                            <div
                              ref={providedDraggable.innerRef}
                              {...providedDraggable.draggableProps}
                              {...providedDraggable.dragHandleProps}
                              className={`p-3 mb-2 bg-white rounded-md shadow-sm border border-gray-200 transition-shadow ${snapshotDraggable.isDragging ? 'shadow-lg border-blue-400' : 'hover:shadow-md'}`}
                            >
                              <div className="flex justify-between items-center mb-1">
                                <span className="text-xs font-mono font-bold text-blue-600">{item.ticket_key}</span>
                                {item.story_points !== null && (
                                  <span className="text-xs px-2 py-0.5 rounded-full bg-gray-100 font-bold text-gray-600">{item.story_points} pts</span>
                                )}
                              </div>
                              <p className="text-sm font-medium text-gray-800 line-clamp-2">{item.title}</p>
                            </div>
                          )}
                        </Draggable>
                      ))}
                    {provided.placeholder}
                  </div>
                )}
              </Droppable>
            </div>
          ))}
        </div>
      </DragDropContext>
    </div>
  );
};
6. End-to-End Synchronisation Sequence & Error Recovery
To ensure system integrity, real-time board updates follow a predictable sequence across client browsers, the WebSocket broadcast hub, and the PostgreSQL backend.
6.1 Step-by-Step Data Flow Sequence
User Action: Developer A drags card PROJ-101 from To Do to In Progress.
Optimistic Local Update: Developer A's browser updates local React state immediately, moving the card visually within < 16ms (60 FPS).
WebSocket Broadcast: Developer A's browser fires a WORK_ITEM_MOVED frame over the active WebSocket connection.
Backend Room Broadcast: FastAPI's ConnectionManager receives the frame and instantly relays it to Developer B's browser connected to the same project_id room.
Peer State Sync: Developer B's browser receives the WORK_ITEM_MOVED payload via useWebSocket hook and updates its local React state, reflecting card movement within < 100ms.
Database Persistence: Developer A's browser simultaneously issues a REST PATCH /api/v1/work-items/PROJ-101 request. FastAPI validates the transaction via WorkItemService and commits the status change to PostgreSQL.
Rollback Handling: If the database update fails (e.g., due to an unhandled workflow rule constraint), Developer A's browser catches the HTTP 400 error, reverts PROJ-101 back to To Do, and broadcasts a corrective event to peers.
7. Developer Implementation & Verification Checklist
Engineering team members can complete Phase 3 by executing the following backend and frontend tasks in sequence:
7.1 Developer Task Matrix
Component Layer
Output File Path
Implementation Task
Verification Metric
Backend Manager
app/websocket/manager.py
Implement ConnectionManager with room mapping and async locking.
Unit test connects multiple mock sockets to room.
Backend Router
app/routers/websocket_router.py
Add JWT authentication and WebSocket route GET /ws/projects/{id}/board.
WebSocket handshake accepts valid JWT, rejects invalid JWT with code 1008.
Frontend Hook
src/hooks/useWebSocket.ts
Build useWebSocket hook with auto-reconnect and heartbeat ping.
Socket reconnects automatically after simulated network drop.
Frontend UI
src/components/ScrumBoard.tsx
Wire hello-pangea/dnd board to optimistic state updates and socket broadcasts.
Card drag updates peer browser board in under 200ms.
7.2 Async Backend Testing Pattern (pytest-asyncio)
Developers can verify the WebSocket connection manager using pytest-asyncio and FastAPI's TestClient:
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_websocket_unauthorized_token():
    """Verifies that WebSocket connection is rejected if token is missing or invalid."""
    with pytest.raises(Exception):
        with client.websocket_connect("/ws/projects/00000000-0000-0000-0000-000000000000/board?token=invalid_jwt"):
            pass