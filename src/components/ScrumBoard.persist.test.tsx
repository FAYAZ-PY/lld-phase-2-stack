import { render, screen, fireEvent, act } from "@testing-library/react";
import { ScrumBoard } from "./ScrumBoard";

const items = [
  { id: "1", key: "SCRUM-1", title: "Login", status: "TODO", storyPoints: 5, position: 0 },
  { id: "2", key: "SCRUM-2", title: "API", status: "IN_PROGRESS", storyPoints: 3, position: 0 },
];
const txt = (id: string) => screen.getByTestId(id).textContent || "";
const flush = () => new Promise(r => setTimeout(r, 10));

const dragTo = async (fromCard: string, toCol: string, data = "1") => {
  const card = screen.getByTestId(fromCard);
  const dt: any = { data, setData(k: string, v: string) { this.data = v; }, getData() { return this.data; } };
  await act(async () => {
    if (data !== "") {
      fireEvent.dragStart(card, { dataTransfer: dt } as any);
    }
    fireEvent.drop(screen.getByTestId(toCol), { dataTransfer: dt } as any);
    await flush();
  });
};

describe("08 - Optimistic + Rollback", () => {
  beforeEach(() => { (global as any).fetch = jest.fn(); });

  it("1 Optimistic move + broadcast + PATCH", async () => {
    (global as any).fetch.mockResolvedValue({ ok: true });
    const onBroadcast = jest.fn(); const onMove = jest.fn();
    render(<ScrumBoard items={items} token="tok123" onBroadcast={onBroadcast} onMove={onMove} />);
    await dragTo("card-1", "column-IN_PROGRESS");
    expect(txt("column-IN_PROGRESS")).toContain("SCRUM-1");
    expect(onBroadcast).toHaveBeenCalledWith("WORK_ITEM_MOVED", expect.objectContaining({ id: "1", status: "IN_PROGRESS" }));
    expect((global as any).fetch).toHaveBeenCalledWith("/api/work-items/1", expect.objectContaining({ method: "PATCH" }));
  });

  it("2 No destination -> no change, no PATCH", async () => {
    const onBroadcast = jest.fn();
    render(<ScrumBoard items={items} onBroadcast={onBroadcast} />);
    await dragTo("card-1", "column-IN_PROGRESS", "");
    expect(txt("column-TODO")).toContain("SCRUM-1");
    expect(onBroadcast).not.toHaveBeenCalled();
    expect((global as any).fetch).not.toHaveBeenCalled();
  });

  it("3 Same column same position -> no PATCH", async () => {
    const onBroadcast = jest.fn();
    render(<ScrumBoard items={items} onBroadcast={onBroadcast} />);
    await dragTo("card-1", "column-TODO");
    expect(txt("column-TODO")).toContain("SCRUM-1");
    expect(onBroadcast).not.toHaveBeenCalled();
    expect((global as any).fetch).not.toHaveBeenCalled();
  });

  it("4 Rollback on PATCH fail + notify", async () => {
    (global as any).fetch.mockRejectedValue(new Error("fail"));
    const onNotify = jest.fn(); const onBroadcast = jest.fn();
    render(<ScrumBoard items={items} onBroadcast={onBroadcast} onNotify={onNotify} />);
    await dragTo("card-1", "column-DONE");
    expect(txt("column-TODO")).toContain("SCRUM-1");
    expect(onNotify).toHaveBeenCalledWith(expect.stringContaining("reverted"));
  });

  it("5 Corrective broadcast after fail", async () => {
    (global as any).fetch.mockRejectedValue(new Error("fail"));
    const onBroadcast = jest.fn();
    render(<ScrumBoard items={items} onBroadcast={onBroadcast} />);
    await dragTo("card-1", "column-DONE");
    expect(onBroadcast).toHaveBeenCalledTimes(2);
    expect(onBroadcast.mock.calls[1]).toEqual(["WORK_ITEM_MOVED", { id: "1", status: "TODO", position: 0 }]);
  });

  it("6 PATCH includes Bearer token", async () => {
    (global as any).fetch.mockResolvedValue({ ok: true });
    render(<ScrumBoard items={items} token="my-secret-token" />);
    await dragTo("card-1", "column-IN_PROGRESS");
    expect((global as any).fetch.mock.calls[0][1].headers.Authorization).toBe("Bearer my-secret-token");
  });
});