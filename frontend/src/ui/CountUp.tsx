import { useEffect, useState } from "react";

/** Counts from 0 to `to`. The final number is the real one; it is shown at once when motion is reduced. */
export function CountUp({ to }: { to: number }) {
  const [v, setV] = useState(to);
  useEffect(() => {
    const calm = typeof window.matchMedia !== "function" || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (calm || to <= 0) { setV(to); return; }
    setV(0);
    let n = 0;
    const id = setInterval(() => { n += 1; setV(n); if (n >= to) clearInterval(id); }, 260);
    return () => clearInterval(id);
  }, [to]);
  return <span aria-label={String(to)}>{v}</span>;
}
