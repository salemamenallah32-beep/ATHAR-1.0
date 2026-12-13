import type { ReactNode } from "react";
import type { AsyncState } from "../useAsync";

export function AsyncView<T>({ state, children }: { state: AsyncState<T>; children: (d: T) => ReactNode }) {
  if (state.status === "loading") return <p role="status" className="text-muted">Loading…</p>;
  if (state.status === "error")
    return <p role="alert" className="rounded-lg border border-raspberry bg-raspberry/10 p-3 text-raspberry-ink">{state.message}</p>;
  return <>{children(state.data)}</>;
}
