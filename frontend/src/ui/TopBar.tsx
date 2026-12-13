import { Bell, ChevronDown, LogOut, Search, X } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import i18n, { type Lang } from "../i18n";
import { Avatar, type AvatarRole } from "./Avatar";
import { EmptyState } from "./States";

/** Popover that closes on Escape or outside click. Minimal and keyboard friendly. */
function Popover({ label, trigger, children }: { label: string; trigger: ReactNode; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!open) return;
    const away = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", away); document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", away); document.removeEventListener("keydown", esc); };
  }, [open]);
  return (
    <div ref={box} className="relative">
      <button type="button" aria-label={label} aria-expanded={open} aria-haspopup="true" onClick={() => setOpen((o) => !o)}
        className="relative inline-flex min-h-11 min-w-11 items-center justify-center gap-1 rounded-md hover:bg-canvas">{trigger}</button>
      {open && <div className="absolute end-0 z-50 mt-2 w-80 max-w-[calc(100vw-2rem)] rounded-2xl border border-line bg-surface p-3 shadow-pop">{children}</div>}
    </div>
  );
}

export interface NotificationItem { id: string; text: string; unread: boolean }

export function NotificationMenu({ items }: { items: NotificationItem[] }) {
  const { t } = useTranslation();
  const unread = items.filter((i) => i.unread).length;
  return (
    <Popover label={`${t("common.notifications")}${unread ? ` (${unread} ${t("common.unread")})` : ""}`}
      trigger={<><Bell size={20} aria-hidden="true" />{unread > 0 && <span className="absolute end-1 top-1 rounded-full bg-raspberry px-1 text-[10px] font-bold text-white">{unread}</span>}</>}>
      <h2 className="mb-2 text-h3 font-semibold">{t("common.notifications")}</h2>
      {items.length === 0 ? <EmptyState title={t("common.noNotifications")} /> : (
        <ul className="space-y-2">
          {items.map((i) => (
            <li key={i.id} className="flex gap-2 text-label">
              <span aria-hidden="true" className={`mt-1.5 size-2 shrink-0 rounded-full ${i.unread ? "bg-cerulean" : "bg-line"}`} />
              <span>{i.text}</span>
            </li>
          ))}
        </ul>
      )}
    </Popover>
  );
}

export function UserMenu({ name, roleLabel, onLogout, avatarRole }: { name: string; roleLabel: string; onLogout: () => void; avatarRole?: AvatarRole }) {
  const { t } = useTranslation();
  return (
    <Popover label={`${name} · ${t("common.account")}`} trigger={<><Avatar name={name} size="sm" role={avatarRole} /><span className="hidden text-label font-semibold sm:inline">{name}</span><ChevronDown size={16} aria-hidden="true" /></>}>
      <p className="font-semibold">{name}</p>
      <p className="mb-2 text-caption text-muted">{roleLabel}</p>
      <button type="button" onClick={onLogout} className="flex min-h-11 w-full items-center gap-2 rounded-md px-2 text-label hover:bg-canvas">
        <LogOut size={16} aria-hidden="true" />{t("common.logout")}
      </button>
    </Popover>
  );
}

export function LanguageSelect() {
  const { t, i18n: i } = useTranslation();
  return (
    <label className="flex items-center gap-1 text-label">
      <span className="sr-only">{t("common.language")}</span>
      <select value={i.language} onChange={(e) => void i18n.changeLanguage(e.target.value as Lang)}
        className="min-h-11 rounded-md border border-line bg-surface px-2 font-semibold">
        <option value="fr">FR</option>
        <option value="ar">AR</option>
      </select>
    </label>
  );
}

/**
 * Full field from sm (640px) up. Below that it is a search ICON that opens the field over the header row.
 * Keyboard: Enter/Space on the icon opens it and moves focus into the field; Escape (or the close button)
 * clears, closes, and returns focus to the icon.
 */
export function SearchBar({ onSearch, placeholder }: { onSearch?: (q: string) => void; placeholder?: string }) {
  const { t } = useTranslation();
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false); // only meaningful below sm
  const input = useRef<HTMLInputElement>(null);
  const opener = useRef<HTMLButtonElement>(null);

  // Move focus only in response to a user action (not on mount, which StrictMode would double-run).
  function openSearch() { setOpen(true); requestAnimationFrame(() => input.current?.focus()); }
  function change(v: string) { setQ(v); onSearch?.(v.trim()); }
  function close() { change(""); setOpen(false); requestAnimationFrame(() => opener.current?.focus()); }

  return (
    <>
      <button ref={opener} type="button" aria-label={t("common.search")} aria-expanded={open} aria-controls="athar-search"
        onClick={openSearch}
        className={`ms-auto inline-flex min-h-11 min-w-11 items-center justify-center rounded-md hover:bg-canvas sm:hidden ${open ? "invisible" : ""}`}>
        <Search size={20} aria-hidden="true" />
      </button>
      <form id="athar-search" role="search" onSubmit={(e) => e.preventDefault()}
        onKeyDown={(e) => { if (e.key === "Escape" && open) { e.stopPropagation(); close(); } }}
        className={`${open ? "absolute inset-0 z-20 flex items-center gap-2 rounded-full bg-surface px-3" : "hidden"} sm:static sm:z-auto sm:flex sm:max-w-md sm:flex-1 sm:bg-transparent sm:px-0`}>
        <div className="relative flex-1">
          <Search aria-hidden="true" size={16} className="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-muted" />
          <input ref={input} type="search" value={q} onChange={(e) => change(e.target.value)} aria-label={t("common.search")}
            placeholder={placeholder ?? t("common.searchPlaceholder")}
            className="min-h-11 w-full rounded-full border border-line bg-canvas ps-9 pe-3 text-label placeholder:text-muted" />
        </div>
        <button type="button" onClick={close} aria-label={t("common.closeSearch")}
          className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-md text-muted hover:bg-canvas sm:hidden">
          <X size={20} aria-hidden="true" />
        </button>
      </form>
    </>
  );
}
