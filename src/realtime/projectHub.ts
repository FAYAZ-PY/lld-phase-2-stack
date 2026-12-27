// In-memory Project Hub - WS room isolation + auth simulation
export type Client = {
  id: string;
  projectId: string;
  onMessage: (msg: any) => void;
  received: any[];
};

export class ProjectHub {
  private rooms = new Map<string, Set<Client>>();

  connect(token: string, projectId: string, onMessage: (msg: any) => void): Client {
    if (!token || !token.startsWith("valid-")) {
      const err: any = new Error("Policy Violation");
      err.code = 1008;
      throw err;
    }
    const client: Client = { id: Math.random().toString(36).slice(2), projectId, onMessage, received: [] };
    if (!this.rooms.has(projectId)) this.rooms.set(projectId, new Set());
    this.rooms.get(projectId)!.add(client);
    return client;
  }

  broadcast(projectId: string, msg: any) {
    const clients = this.rooms.get(projectId);
    if (!clients) return;
    clients.forEach(c => { c.received.push(msg); c.onMessage(msg); });
  }

  disconnect(client: Client) {
    this.rooms.get(client.projectId)?.delete(client);
  }
}