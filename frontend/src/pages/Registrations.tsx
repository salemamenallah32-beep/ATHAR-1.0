import { useState } from "react";
import { api } from "../api/client";
import { AsyncView } from "../components/AsyncView";
import { Button } from "../components/Button";
import { Card } from "../components/EvidenceBadge";
import { useAsync } from "../useAsync";

export function Registrations() {
  const state = useAsync(() => api.listRegistrations(), []);
  const [method, setMethod] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<Record<string, string>>({});

  async function verify(id: string) {
    try {
      await api.decideRegistration(id, "verified", method[id] ?? "");
      setMsg((m) => ({ ...m, [id]: "Verified (demo: not saved)." }));
    } catch (e) {
      setMsg((m) => ({ ...m, [id]: e instanceof Error ? e.message : "Failed." }));
    }
  }

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Pending registrations</h1>
      <p className="text-muted">Matching names is not enough. Record how you verified the parent–child relationship.</p>
      <AsyncView state={state}>
        {(rows) => (
          <ul className="space-y-3">
            {rows.map((r) => (
              <li key={r.id}>
                <Card>
                  <h2 className="font-semibold">{r.child_display_name}</h2>
                  <p className="text-sm text-muted">Submitted by {r.guardian_display_name} ({r.relationship}) · {r.status}</p>
                  <label htmlFor={`m-${r.id}`} className="mt-3 block text-sm font-semibold">How was the relationship verified?</label>
                  <input id={`m-${r.id}`} className="mt-1 w-full rounded-lg border border-line p-2"
                    value={method[r.id] ?? ""} onChange={(e) => setMethod((m) => ({ ...m, [r.id]: e.target.value }))} />
                  <div className="mt-3 flex items-center gap-3">
                    <Button onClick={() => verify(r.id)}>Verify</Button>
                    {msg[r.id] && <span role="status" className="text-sm text-muted">{msg[r.id]}</span>}
                  </div>
                </Card>
              </li>
            ))}
          </ul>
        )}
      </AsyncView>
    </div>
  );
}
