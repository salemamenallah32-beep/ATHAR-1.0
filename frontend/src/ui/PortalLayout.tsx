import type { ReactNode } from "react";
import { Outlet } from "react-router-dom";
import { useTranslation } from "react-i18next";
import type { AvatarRole } from "./Avatar";
import { BottomNav } from "./BottomNav";
import { LogoTile } from "./LogoTile";
import type { NavItem } from "./nav";
import { Sidebar } from "./Sidebar";
import { LanguageSelect, NotificationMenu, SearchBar, UserMenu, type NotificationItem } from "./TopBar";

export interface PortalConfig {
  nav: NavItem[];            // full list (sidebar)
  bottomPrimary: NavItem[];  // up to 3 shown in the bottom bar
  bottomMore: NavItem[];     // rest, in the "More" sheet
  footerNav?: NavItem[];
  user: { name: string; roleLabel: string; avatarRole?: AvatarRole };
  notifications: NotificationItem[];
  onLogout: () => void;
  banner?: ReactNode;        // e.g. a "demo data" notice
  onSearch?: (q: string) => void;
  searchPlaceholder?: string;
}

/**
 * Shared shell: sidebar on lg+, bottom nav + compact header below lg.
 * Layout only. The role/permissions that decide WHICH config is passed come from the backend.
 */
export function PortalLayout({ cfg }: { cfg: PortalConfig }) {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:m-2 focus:rounded focus:bg-white focus:p-2">{t("common.skip")}</a>
      <Sidebar items={cfg.nav} footerItems={cfg.footerNav} figure={cfg.user.avatarRole} />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="relative flex items-center gap-2 px-4 pt-4 sm:px-14">
          <span className="lg:hidden"><LogoTile size={56} /></span>
          <SearchBar onSearch={cfg.onSearch} placeholder={cfg.searchPlaceholder} />
          <LanguageSelect />
          <NotificationMenu items={cfg.notifications} />
          <UserMenu name={cfg.user.name} roleLabel={cfg.user.roleLabel} avatarRole={cfg.user.avatarRole} onLogout={cfg.onLogout} />
        </header>
        {cfg.banner && <div className="px-4 pt-3 sm:px-14">{cfg.banner}</div>}
        <main id="main" className="w-full flex-1 pb-28 lg:pb-8"><Outlet /></main>
      </div>
      <BottomNav primary={cfg.bottomPrimary} more={cfg.bottomMore} />
    </div>
  );
}
