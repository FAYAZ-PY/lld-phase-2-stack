import React, { useEffect, useState } from "react";

export type WorkItem = { id: string; key: string; title: string; status: string; storyPoints?: number; position?: number };
export type MoveInfo = { itemId: string; from: string; to: string; fromIndex: number; toIndex: number };

const COLUMNS = [
  { id: "TODO", label: "To Do" },
  { id: "IN_PROGRESS", label: "In Progress" },
  { id: "IN_REVIEW", label: "In Review" },
  { id: "DONE", label: "Done" },
];

export function ScrumBoard({ items: initial, status = "DISCONNECTED", onMove, peerEvent, token = "tok", onBroadcast, onNotify }: {
  items: WorkItem[];
  status?: string;
  onMove?: (m: MoveInfo) => void;
  peerEvent?: { event: string; payload: { id: string; status: string; position: number } } | null;
  token?: string;
  onBroadcast?: (event: string, payload: any) => void;
  onNotify?: (msg: string) => void;
}) {
  const [items, setItems] = useState<WorkItem[]>(initial);
  useEffect(() => { setItems(initial); }, [initial]);

  useEffect(() => {
    if (!peerEvent || peerEvent.event !== "WORK_ITEM_MOVED") return;
    const { id, status: newStatus, position } = peerEvent.payload;
    setItems(prev => {
      if (!prev.find(i => i.id === id)) return prev;
      return prev.map(i => i.id === id ? { ...i, status: newStatus, position } : i);
    });
  }, [peerEvent]);

  const onDragStart = (e: React.DragEvent, id: string) => { e.dataTransfer.setData("text/plain", id); };

  const handleDrop = async (e: React.DragEvent, to: string) => {
    e.preventDefault();
    const itemId = e.dataTransfer.getData("text/plain");
    if (!itemId) return;
    const item = items.find(i => i.id === itemId);
    if (!item) return;
    const from = item.status;
    if (from === to) return;
    const fromIndex = items.filter(i => i.status === from).findIndex(i => i.id === itemId);
    const toIndex = items.filter(i => i.status === to).length;
    const prevStatus = item.status;
    const prevPos = item.position ?? 0;
    const move: MoveInfo = { itemId, from, to, fromIndex, toIndex };

    setItems(prev => prev.map(i => i.id === itemId ? { ...i, status: to, position: toIndex } : i));
    onMove?.(move);
    onBroadcast?.("WORK_ITEM_MOVED", { id: itemId, status: to, position: toIndex });

    try {
      const res = await fetch(`/api/work-items/${itemId}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json", "Authorization": `Bearer ${token}` },
        body: JSON.stringify({ status: to, position: toIndex }),
      });
      if (!res.ok) throw new Error("PATCH failed");
    } catch (err) {
      setItems(prev => prev.map(i => i.id === itemId ? { ...i, status: prevStatus, position: prevPos } : i));
      onNotify?.("Update failed and was reverted");
      onBroadcast?.("WORK_ITEM_MOVED", { id: itemId, status: prevStatus, position: prevPos });
    }
  };

  return (
    <div>
      <div data-testid="sync-status" data-status={status}>{status === "CONNECTED" ? "● Connected" : status === "RECONNECTING" ? "● Reconnecting" : `● ${status}`}</div>
      <div style={{ display: "flex", gap: 12 }}>
        {COLUMNS.map(col => (
          <div key={col.id} data-testid={`column-${col.id}`} onDragOver={e => e.preventDefault()} onDrop={e => handleDrop(e, col.id)}>
            <h3>{col.label}</h3>
            {items.filter(i => i.status === col.id).sort((a,b)=>(a.position??0)-(b.position??0)).map(card => (
              <div key={card.id} data-testid={`card-${card.id}`} draggable onDragStart={e => onDragStart(e, card.id)}>
                <span>{card.key}</span> <span>{card.title}</span>
                {card.storyPoints != null && <span>{card.storyPoints} pts</span>}
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}