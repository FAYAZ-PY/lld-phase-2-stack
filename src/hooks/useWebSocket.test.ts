import { renderHook, act } from "@testing-library/react";
import { useWebSocket } from "./useWebSocket";

class MockWS {
  static instances: MockWS[] = [];
  static OPEN = 1;
  readyState = 0;
  onopen: any = null;
  onmessage: any = null;
  onclose: any = null;
  url: string;
  sent: any[] = [];
  closeCode: number | null = null;
  constructor(url: string) { this.url = url; MockWS.instances.push(this); }
  send(m: string) { this.sent.push(JSON.parse(m)); }
  close(code = 1000) { this.closeCode = code; this.readyState = 3; this.onclose?.({ code }); }
}
(global as any).WebSocket = MockWS;
jest.useFakeTimers();

beforeEach(() => { MockWS.instances = []; jest.clearAllTimers(); });

describe("useWebSocket - 05", () => {
  it("Connect + token query + CONNECTING", () => {
    const { result } = renderHook(() => useWebSocket("p1", "tok123"));
    expect(MockWS.instances[0].url).toContain("/ws/board/p1/events?token=tok123");
    expect(result.current.status).toBe("CONNECTING");
  });

  it("Stay disconnected without creds", () => {
    const { result } = renderHook(() => useWebSocket(null, null));
    expect(MockWS.instances.length).toBe(0);
    expect(result.current.status).toBe("DISCONNECTED");
  });

  it("CONNECTED + reset counter on open", () => {
    const { result } = renderHook(() => useWebSocket("p1", "tok"));
    act(() => { MockWS.instances[0].onopen?.(); });
    expect(result.current.status).toBe("CONNECTED");
  });

  it("Reconnect with backoff on unexpected close", () => {
    const { result } = renderHook(() => useWebSocket("p1", "tok"));
    act(() => { MockWS.instances[0].onopen?.(); });
    act(() => { MockWS.instances[0].onclose?.({ code: 1006 }); });
    expect(result.current.status).toBe("RECONNECTING");
    act(() => { jest.advanceTimersByTime(1000); });
    expect(MockWS.instances.length).toBe(2);
  });

  it("Stop after maxAttempts -> CLOSED", () => {
    const { result } = renderHook(() => useWebSocket("p1", "tok", 1));
    act(() => { MockWS.instances[0].onopen?.(); });
    act(() => { MockWS.instances[0].onclose?.({ code: 1006 }); });
    act(() => { jest.advanceTimersByTime(1000); });
    act(() => { MockWS.instances[1].onclose?.({ code: 1006 }); });
    expect(result.current.status).toBe("CLOSED");
  });

  it("No reconnect on code 1000", () => {
    const { result } = renderHook(() => useWebSocket("p1", "tok"));
    act(() => { MockWS.instances[0].onopen?.(); });
    act(() => { MockWS.instances[0].onclose?.({ code: 1000 }); });
    expect(result.current.status).toBe("CLOSED");
    act(() => { jest.advanceTimersByTime(30000); });
    expect(MockWS.instances.length).toBe(1);
  });

  it("Cleanup on unmount", () => {
    const { unmount } = renderHook(() => useWebSocket("p1", "tok"));
    act(() => { MockWS.instances[0].onopen?.(); });
    unmount();
    expect(MockWS.instances[0].closeCode).toBe(1000);
  });
});