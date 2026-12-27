import { render, screen, fireEvent } from "@testing-library/react";
import { ScrumBoard } from "./ScrumBoard";

const items = [
  { id: "1", key: "SCRUM-1", title: "Login page", status: "TODO", storyPoints: 5, position: 0 },
  { id: "2", key: "SCRUM-2", title: "API setup", status: "IN_PROGRESS", storyPoints: 3, position: 0 },
  { id: "3", key: "SCRUM-3", title: "Tests", status: "DONE", position: 0 },
];
const txt = (id: string) => screen.getByTestId(id).textContent || "";

describe("07 - ScrumBoard", () => {
  it("1 Render columns + cards + points", () => {
    render(<ScrumBoard items={items} status="CONNECTED" />);
    expect(screen.getByText("To Do")).toBeTruthy();
    expect(screen.getByText("In Progress")).toBeTruthy();
    expect(screen.getByText("In Review")).toBeTruthy();
    expect(screen.getByText("Done")).toBeTruthy();
    expect(txt("column-TODO")).toContain("SCRUM-1");
    expect(txt("column-TODO")).toContain("Login page");
    expect(screen.getByText("5 pts")).toBeTruthy();
  });

  it("2 Drag card reports source/dest", () => {
    const onMove = jest.fn();
    render(<ScrumBoard items={items} onMove={onMove} />);
    const card = screen.getByTestId("card-1");
    const dt: any = { data: "1", setData(k: string, v: string) { this.data = v; }, getData() { return this.data; } };
    fireEvent.dragStart(card, { dataTransfer: dt } as any);
    fireEvent.drop(screen.getByTestId("column-IN_PROGRESS"), { dataTransfer: dt } as any);
    expect(onMove).toHaveBeenCalledWith(expect.objectContaining({ itemId: "1", from: "TODO", to: "IN_PROGRESS" }));
  });

  it("3 Apply peer WORK_ITEM_MOVED", () => {
    const { rerender } = render(<ScrumBoard items={items} />);
    expect(txt("column-TODO")).toContain("SCRUM-1");
    rerender(<ScrumBoard items={items} peerEvent={{ event: "WORK_ITEM_MOVED", payload: { id: "1", status: "DONE", position: 0 } }} />);
    expect(txt("column-DONE")).toContain("SCRUM-1");
  });

  it("4 Ignore peer for unknown item", () => {
    const { rerender } = render(<ScrumBoard items={items} />);
    rerender(<ScrumBoard items={items} peerEvent={{ event: "WORK_ITEM_MOVED", payload: { id: "999", status: "DONE", position: 0 } }} />);
    expect(txt("column-TODO")).toContain("SCRUM-1");
    expect(txt("column-DONE")).not.toContain("SCRUM-1");
  });

  it("5 Show sync status", () => {
    const { rerender } = render(<ScrumBoard items={items} status="CONNECTED" />);
    expect(txt("sync-status")).toContain("Connected");
    rerender(<ScrumBoard items={items} status="RECONNECTING" />);
    expect(txt("sync-status")).toContain("Reconnecting");
    expect(screen.getByTestId("sync-status").getAttribute("data-status")).toBe("RECONNECTING");
  });
});