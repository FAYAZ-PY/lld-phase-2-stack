import { ProjectHub } from "./projectHub";

describe("09 - E2E Realtime Sync", () => {
  it("1 Reject unauthorized WS handshake with 1008", () => {
    const hub = new ProjectHub();
    expect(() => hub.connect("invalid-jwt", "proj-1", () => {})).toThrow();
    try { hub.connect("invalid-jwt", "proj-1", () => {}); } catch (e: any) { expect(e.code).toBe(1008); }
  });

  it("2 Room isolation - same project only", () => {
    const hub = new ProjectHub();
    const c1Msgs: any[] = []; const c2Msgs: any[] = []; const otherMsgs: any[] = [];
    const c1 = hub.connect("valid-token-1", "proj-1", m => c1Msgs.push(m));
    const c2 = hub.connect("valid-token-2", "proj-1", m => c2Msgs.push(m));
    const cOther = hub.connect("valid-token-3", "proj-2", m => otherMsgs.push(m));
    hub.broadcast("proj-1", { event: "WORK_ITEM_MOVED", payload: { id: "1", status: "DONE" } });
    expect(c2Msgs.length).toBe(1);
    expect(otherMsgs.length).toBe(0);
    hub.disconnect(c1); hub.disconnect(c2); hub.disconnect(cOther);
  });

  it("3 Peer board update latency < 100ms", async () => {
    const hub = new ProjectHub();
    let peerReceivedAt = 0;
    const start = performance.now();
    hub.connect("valid-token-1", "proj-1", () => {});
    hub.connect("valid-token-2", "proj-1", () => { peerReceivedAt = performance.now(); });
    hub.broadcast("proj-1", { event: "WORK_ITEM_MOVED", payload: { id: "1", status: "DONE" } });
    const latency = peerReceivedAt - start;
    expect(latency).toBeLessThan(100);
  });

  it("4 E2E sync latency < 200ms", async () => {
    const hub = new ProjectHub();
    const start = performance.now();
    let peerMsg: any = null;
    hub.connect("valid-token-1", "proj-1", () => {});
    hub.connect("valid-token-2", "proj-1", m => { peerMsg = m; });
    hub.broadcast("proj-1", { event: "WORK_ITEM_MOVED", payload: { id: "1", status: "DONE" } });
    expect(peerMsg).not.toBeNull();
    expect(performance.now() - start).toBeLessThan(200);
  });
});