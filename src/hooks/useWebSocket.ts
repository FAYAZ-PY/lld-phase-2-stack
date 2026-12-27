import { useEffect, useRef, useState, useCallback } from "react";

export type WSStatus = "DISCONNECTED" | "CONNECTING" | "CONNECTED" | "RECONNECTING" | "CLOSED";
export type WSMessage = { event: string; projectId: string; payload?: any };

export function useWebSocket(
  projectId: string | null,
  token: string | null,
  maxAttempts = 5,
  onMessage?: (msg: WSMessage) => void
) {
  const [status, setStatus] = useState<WSStatus>("DISCONNECTED");
  const wsRef = useRef<WebSocket | null>(null);
  const attemptsRef = useRef(0);
  const reconnectTimer = useRef<any>(null);
  const heartbeatTimer = useRef<any>(null);
  const onMessageRef = useRef(onMessage);
  onMessageRef.current = onMessage;
  const shouldReconnect = useRef(true);

  const connect = useCallback(() => {
    if (!projectId || !token) return;
    setStatus(attemptsRef.current > 0 ? "RECONNECTING" : "CONNECTING");
    const ws = new WebSocket(`ws://localhost:8000/ws/board/${projectId}/events?token=${token}`);
    wsRef.current = ws;

    ws.onopen = () => {
      attemptsRef.current = 0;
      setStatus("CONNECTED");
      heartbeatTimer.current = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ event: "PING", projectId, payload: {} }));
        }
      }, 30000);
    };

    ws.onmessage = (e) => {
      try {
        const msg: WSMessage = JSON.parse(e.data);
        if (msg.event === "PONG") return;
        onMessageRef.current?.(msg);
      } catch (err) {
        console.error("Malformed WS message", err);
      }
    };

    ws.onclose = (e) => {
      clearInterval(heartbeatTimer.current);
      if (!shouldReconnect.current || e.code === 1000) { setStatus("CLOSED"); return; }
      if (attemptsRef.current >= maxAttempts) { setStatus("CLOSED"); return; }
      setStatus("RECONNECTING");
      const delay = Math.min(1000 * Math.pow(2, attemptsRef.current), 30000);
      attemptsRef.current += 1;
      reconnectTimer.current = setTimeout(connect, delay);
    };
  }, [projectId, token, maxAttempts]);

  useEffect(() => {
    shouldReconnect.current = true;
    connect();
    return () => {
      shouldReconnect.current = false;
      clearInterval(heartbeatTimer.current);
      clearTimeout(reconnectTimer.current);
      if (wsRef.current) wsRef.current.close(1000);
    };
  }, [connect]);

  const sendMessage = useCallback((event: string, payload: any = {}): boolean => {
    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) {
      console.warn("WS not open, send failed");
      return false;
    }
    ws.send(JSON.stringify({ event, projectId, payload }));
    return true;
  }, [projectId]);

  return { status, sendMessage };
}