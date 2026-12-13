import type { ReactNode } from "react";

export type Evidence = "signal" | "hypothesis" | "confirmed" | "missing" | "conflict";

// Each state differs by WORDING and ICON, never by colour alone.
const STYLE: Record<Evidence, { label: string; icon: string; cls: string }> = {
  signal:     { label: "Observed signal",     icon: "●", cls: "border-cerulean bg-cerulean/10 text-cerulean-ink" },
  hypothesis: { label: "Hypothesis · not confirmed", icon: "?", cls: "border-marigold border-dashed bg-marigold/15 text-marigold-ink" },
  confirmed:  { label: "Confirmed",           icon: "✓", cls: "border-leaf bg-leaf/10 text-leaf-ink" },
  missing:    { label: "Missing information", icon: "…", cls: "border-muted border-dotted bg-canvas text-muted" },
  conflict:   { label: "Sources disagree",    icon: "≠", cls: "border-raspberry bg-raspberry/10 text-raspberry-ink" },
};

export function EvidenceBadge({ kind }: { kind: Evidence }) {
  const s = STYLE[kind];
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${s.cls}`}>
      <span aria-hidden="true">{s.icon}</span>
      {s.label}
    </span>
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`rounded-xl border border-line bg-surface p-5 shadow-sm ${className}`}>{children}</section>;
}
