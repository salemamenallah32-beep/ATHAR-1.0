import { useEffect, useState } from "react";

export type AsyncState<T> =
  | { status: "loading" } | { status: "error"; message: string } | { status: "ready"; data: T };

export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]): AsyncState<T> {
  const [s, setS] = useState<AsyncState<T>>({ status: "loading" });
  useEffect(() => {
    let live = true;
    setS({ status: "loading" });
    fn().then((data) => live && setS({ status: "ready", data }),
              (e: unknown) => live && setS({ status: "error", message: e instanceof Error ? e.message : "Something went wrong." }));
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return s;
}
