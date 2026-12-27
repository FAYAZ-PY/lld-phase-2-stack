import { useEffect, useRef, useState, useCallback } from "react";
export type WSStatus = "DISCONNECTED" | "CONNECTING" | "CONNECTED" | "RECONNECTING" | "CLOSED";
export function useWebSocket(projectId: string | null, token: string | null, maxAttempts = 5) {
  const [status, setStatus] = useState<WSStatus>("DISCONNECTED");
  const [lastMessage, setLastMessage] = useState<any>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectRef = useRef<any>(null);
  const heartbeatRef = useRef<any>(null);
  const attemptsRef = useRef(0);
  const closedByUsRef = useRef(false);
  const connect = useCallback(() => {
    if (!projectId || !token) return;
    setStatus("CONNECTING");
    const ws = new WebSocket(`ws://localhost:8000/ws/board/${projectId}/events?token=${token}`);
    wsRef.current = ws;
    ws.onopen = () => {
      setStatus("CONNECTED");
      attemptsRef.current = 0;
      heartbeatRef.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ type: "PING", payload: {}, user: "client" }));
      }, 30000);
    };
    ws.onmessage = (e) => setLastMessage(JSON.parse(e.data));
    ws.onclose = (e) => {
      if (heartbeatRef.current) clearInterval(heartbeatRef.current);
      if (e.code === 1000 || closedByUsRef.current) { setStatus("CLOSED"); return; }
      if (attemptsRef.current >= maxAttempts) { setStatus("CLOSED"); return; }
      setStatus("RECONNECTING");
      const delay = Math.min(1000 * 2 ** attemptsRef.current, 30000);
      attemptsRef.current += 1;
      reconnectRef.current = setTimeout(connect, delay);
    };
  }, [projectId, token, maxAttempts]);
  useEffect(() => {
    closedByUsRef.current = false;
    connect();
    return () => {
      closedByUsRef.current = true;
      if (heartbeatRef.current) clearInterval(heartbeatRef.current);
      if (reconnectRef.current) clearTimeout(reconnectRef.current);
      if (wsRef.current) wsRef.current.close(1000);
      setStatus("CLOSED");
    };
  }, [connect]);
  const send = useCallback((msg: any) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) wsRef.current.send(JSON.stringify(msg));
  }, []);
  return { status, lastMessage, send };
}