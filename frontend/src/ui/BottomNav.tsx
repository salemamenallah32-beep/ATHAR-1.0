import { MoreHorizontal } from "lucide-react";
import { useState } from "react";
import { NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Dialog } from "./Dialog";
import type { NavItem } from "./nav";

/** Fixed bottom navigation below lg: up to 3 primary destinations + "More" sheet for the rest. */
export function BottomNav({ primary, more }: { primary: NavItem[]; more: NavItem[] }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const cell = "flex min-h-14 flex-1 flex-col items-center justify-center gap-0.5 text-caption font-medium";
  return (
    <>
      <nav aria-label={t("common.mainNav")} className="fixed inset-x-0 bottom-0 z-40 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] lg:hidden">
        <ul className="flex">
          {primary.map((n) => (
            <li key={n.to} className="flex flex-1">
              <NavLink to={n.to} end className={({ isActive }) => `${cell} ${isActive ? "text-cerulean-ink" : "text-muted"}`}>
                <span className="relative">
                  <n.Icon size={22} aria-hidden="true" />
                  {n.badge ? <span className="absolute -top-1 -end-2 rounded-full bg-raspberry px-1 text-[10px] font-bold text-white">{n.badge}</span> : null}
                </span>
                {n.label}
              </NavLink>
            </li>
          ))}
          {more.length > 0 && (
            <li className="flex flex-1">
              <button type="button" onClick={() => setOpen(true)} className={`${cell} text-muted`} aria-haspopup="dialog">
                <MoreHorizontal size={22} aria-hidden="true" />{t("nav.more")}
              </button>
            </li>
          )}
        </ul>
      </nav>
      <Dialog open={open} title={t("nav.more")} onClose={() => setOpen(false)}>
        <ul className="space-y-1">
          {more.map((n) => (
            <li key={n.to}>
              <NavLink to={n.to} onClick={() => setOpen(false)} className="flex min-h-11 items-center gap-3 rounded-xl px-2 hover:bg-canvas">
                <n.Icon size={20} aria-hidden="true" />{n.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </Dialog>
    </>
  );
}
