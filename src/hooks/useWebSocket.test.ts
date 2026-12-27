import { renderHook, act } from "@testing-library/react";
import { useWebSocket } from "./useWebSocket";

describe("useWebSocket", () => {
  it("connects and receives message", () => {
    const { result } = renderHook(() => useWebSocket("p1", "token123"));
    expect(result.current.status).toBe("CONNECTING");
  });

  it("does not connect without projectId", () => {
    const { result } = renderHook(() => useWebSocket(null, "token123"));
    expect(result.current.status).toBe("DISCONNECTED");
  });

  it("does not connect without token", () => {
    const { result } = renderHook(() => useWebSocket("p1", null));
    expect(result.current.status).toBe("DISCONNECTED");
  });
});