import { NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";
import logo from "../assets/brand/athar-logo-white.png";
import { Blob } from "./Blobs";
import type { AvatarRole } from "./Avatar";
import { FIGURE } from "./figures";
import type { NavItem } from "./nav";

const DOTS = ["bg-cerulean", "bg-marigold", "bg-raspberry", "bg-leaf"];

/** Navy sidebar (lg+), fixed to the viewport height. Text links with a colour dot; no icon chips. The new logo sits directly on navy. */
export function Sidebar({ items, footerItems = [], figure }: { items: NavItem[]; footerItems?: NavItem[]; figure?: AvatarRole }) {
  const { t } = useTranslation();
  const render = (n: NavItem, i: number) => (
    <li key={n.to}>
      <NavLink to={n.to} end
        className={({ isActive }) => `group flex min-h-12 items-center gap-3 border-b border-white/10 px-1 py-2 font-bold transition ${isActive ? "text-lg text-white" : "text-[#cdd8e8] hover:text-white"}`}>
        {({ isActive }) => (
          <>
            <span aria-hidden="true" className={`size-2.5 shrink-0 rounded-full transition-transform group-hover:scale-150 ${DOTS[i % 4]}`} />
            <span className="flex-1">{n.label}</span>
            {n.badge ? <span className="rounded-full bg-raspberry px-2 text-caption font-bold text-white" aria-label={`${n.badge} ${t("common.unread")}`}>{n.badge}</span> : null}
            {isActive && <span aria-hidden="true" className="h-1.5 w-7 rounded-full bg-marigold" />}
          </>
        )}
      </NavLink>
    </li>
  );
  return (
    <aside className="sticky top-0 hidden h-screen w-[268px] shrink-0 flex-col self-start overflow-hidden rounded-e-[90px] bg-navy px-6 pt-6 text-white lg:flex">
      <img src={logo} alt="ATHAR أثر" width={196} height={196} className="relative z-10 mx-auto mb-4 w-48" />
      <nav aria-label={t("common.mainNav")} className="relative z-10">
        <ul>{items.map(render)}</ul>
        {footerItems.length > 0 && <ul className="mt-3">{footerItems.map((n, i) => render(n, i + items.length))}</ul>}
      </nav>
      <Blob shape="a" fill="#19A5D8" size={300} className="-bottom-16 -start-20 hidden animate-morph [@media(min-height:1000px)]:block" />
      {figure && <img src={FIGURE[figure]} alt="" aria-hidden="true" className="pointer-events-none absolute bottom-0 start-1/2 z-10 h-52 w-auto -translate-x-1/2 rtl:translate-x-1/2 [@media(max-height:840px)]:hidden" />}
    </aside>
  );
}
