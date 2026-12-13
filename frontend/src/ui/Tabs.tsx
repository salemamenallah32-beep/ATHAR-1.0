import { useId, useRef, useState, type KeyboardEvent, type ReactNode } from "react";

export interface TabDef { id: string; label: string; content: ReactNode }

/** Accessible tabs: roving tabindex, Arrow/Home/End keys, and RTL-aware arrow direction. */
export function Tabs({ tabs, label }: { tabs: TabDef[]; label: string }) {
  const uid = useId();
  const [active, setActive] = useState(tabs[0]?.id);
  const refs = useRef<Record<string, HTMLButtonElement | null>>({});

  function onKey(e: KeyboardEvent, i: number) {
    const rtl = document.documentElement.dir === "rtl";
    const next = e.key === (rtl ? "ArrowLeft" : "ArrowRight") ? i + 1
      : e.key === (rtl ? "ArrowRight" : "ArrowLeft") ? i - 1
      : e.key === "Home" ? 0 : e.key === "End" ? tabs.length - 1 : null;
    if (next === null) return;
    e.preventDefault();
    const t = tabs[(next + tabs.length) % tabs.length];
    setActive(t.id);
    refs.current[t.id]?.focus();
  }

  return (
    <div>
      <div role="tablist" aria-label={label} className="flex gap-2 overflow-x-auto pb-1">
        {tabs.map((t, i) => (
          <button key={t.id} ref={(el) => { refs.current[t.id] = el; }} role="tab" type="button"
            id={`${uid}-tab-${t.id}`} aria-controls={`${uid}-panel-${t.id}`}
            aria-selected={active === t.id} tabIndex={active === t.id ? 0 : -1}
            onClick={() => setActive(t.id)} onKeyDown={(e) => onKey(e, i)}
            className={`min-h-11 whitespace-nowrap rounded-full px-5 text-label font-bold ${active === t.id ? "bg-cerulean text-navy" : "bg-surface text-muted ring-1 ring-line hover:text-navy"}`}>
            {t.label}
          </button>
        ))}
      </div>
      {tabs.map((t) => (
        <div key={t.id} role="tabpanel" id={`${uid}-panel-${t.id}`} aria-labelledby={`${uid}-tab-${t.id}`}
             hidden={active !== t.id} tabIndex={0} className="pt-4">
          {active === t.id && t.content}
        </div>
      ))}
    </div>
  );
}
