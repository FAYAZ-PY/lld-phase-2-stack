import { renderHook, act } from "@testing-library/react";
import { useWebSocket } from "./useWebSocket";

class MockWS {
  static instances: MockWS[] = [];
  static OPEN = 1; static CONNECTING = 0; static CLOSED = 3;
  readyState = 0; onopen: any = null; onmessage: any = null; onclose: any = null;
  url: string; sent: string[] = [];
  constructor(url: string) { this.url = url; MockWS.instances.push(this); }
  send(m: string) { this.sent.push(m); }
  close(code = 1000) { this.readyState = 3; this.onclose?.({ code }); }
}
(global as any).WebSocket = MockWS;
jest.useFakeTimers();
beforeEach(() => { MockWS.instances = []; jest.clearAllTimers(); jest.spyOn(console, "warn").mockImplementation(()=>{}); jest.spyOn(console, "error").mockImplementation(()=>{}); });
afterEach(() => { jest.restoreAllMocks(); });
const open = () => act(()=>{ MockWS.instances[0].readyState=1; MockWS.instances[0].onopen?.(); });

describe("06 - Send and receive messages", () => {
  it("1 Send through open socket", () => {
    const { result } = renderHook(() => useWebSocket("p1", "tok"));
    open();
    let ok = false;
    act(() => { ok = result.current.sendMessage("CARD_MOVED", { cardId: "c1" }); });
    expect(ok).toBe(true);
    expect(JSON.parse(MockWS.instances[0].sent[0])).toEqual({ event: "CARD_MOVED", projectId: "p1", payload: { cardId: "c1" } });
  });

  it("2 Do not send when not open + report failure", () => {
    const { result } = renderHook(() => useWebSocket("p1", "tok"));
    let ok = true;
    act(() => { ok = result.current.sendMessage("CARD_MOVED", {}); });
    expect(ok).toBe(false);
    expect(MockWS.instances[0].sent.length).toBe(0);
    expect(console.warn).toHaveBeenCalled();
  });

  it("3 Heartbeat PING every 30s if open", () => {
    renderHook(() => useWebSocket("p1", "tok"));
    open();
    act(() => { jest.advanceTimersByTime(30000); });
    expect(JSON.parse(MockWS.instances[0].sent[0]).event).toBe("PING");
  });

  it("4 Ignore PONG", () => {
    const cb = jest.fn();
    renderHook(() => useWebSocket("p1", "tok", 5, cb));
    open();
    act(() => { MockWS.instances[0].onmessage?.({ data: JSON.stringify({ event: "PONG", projectId: "p1" }) }); });
    expect(cb).not.toHaveBeenCalled();
  });

  it("5 Deliver valid event to callback", () => {
    const cb = jest.fn();
    renderHook(() => useWebSocket("p1", "tok", 5, cb));
    open();
    act(() => { MockWS.instances[0].onmessage?.({ data: JSON.stringify({ event: "CARD_MOVED", projectId: "p1", payload: { cardId: "c1" } }) }); });
    expect(cb).toHaveBeenCalledWith({ event: "CARD_MOVED", projectId: "p1", payload: { cardId: "c1" } });
  });

  it("6 Malformed -> report, no callback", () => {
    const cb = jest.fn();
    renderHook(() => useWebSocket("p1", "tok", 5, cb));
    open();
    act(() => { MockWS.instances[0].onmessage?.({ data: "{bad json" }); });
    expect(cb).not.toHaveBeenCalled();
    expect(console.error).toHaveBeenCalled();
  });
});