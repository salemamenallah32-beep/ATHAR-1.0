import { Bell, CalendarDays, FolderOpen, HelpCircle, History, Home, LineChart, MessageSquare, Route as RouteIcon, Settings, Users } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Route, Routes, useNavigate } from "react-router-dom";
import { onUnauthorized, setToken } from "../../api/httpClient";
import { api } from "../../api/client";
import { relativeDay } from "../../i18n";
import { PortalLayout, type PortalConfig } from "../../ui/PortalLayout";
import { Alert, EmptyState, ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";
import { ParentDataContext } from "./context";
import { ParentHome } from "./ParentHome";

const BASE = "/portal/parent";

function ComingSoon() {
  const { t } = useTranslation();
  return <EmptyState title={t("parent.comingSoon")} action={<Link to={BASE} className="inline-flex min-h-11 items-center text-label font-semibold text-cerulean-ink underline">{t("nav.home")}</Link>} />;
}

/**
 * Parent portal shell. Which portal a user sees must be decided by the BACKEND-verified role;
 * this route is only reachable from the visual demo until real authentication exists.
 */
export function ParentPortal() {
  const { t } = useTranslation();
  const [attempt, setAttempt] = useState(0);
  const [query, setQuery] = useState("");
  const state = useAsync(() => api.getParentDashboard(), [attempt]);
  const navigate = useNavigate();
  // Session expired (401 with a token): the client clears the token, we send the user back to sign in.
  useEffect(() => onUnauthorized(() => navigate("/login", { replace: true })), [navigate]);

  const data = state.status === "ready" ? state.data : null;
  const cfg: PortalConfig | null = useMemo(() => {
    if (!data) return null;
    const unread = data.notifications.filter((n) => n.unread).length;
    const nav = [
      { to: BASE, label: t("nav.home"), Icon: Home },
      { to: `${BASE}/children`, label: t("nav.children"), Icon: Users },
      { to: `${BASE}/notifications`, label: t("nav.notifications"), Icon: Bell, badge: unread || undefined },
      { to: `${BASE}/messages`, label: t("nav.messages"), Icon: MessageSquare },
      { to: `${BASE}/appointments`, label: t("nav.appointments"), Icon: CalendarDays },
      { to: `${BASE}/documents`, label: t("nav.documents"), Icon: FolderOpen },
      { to: `${BASE}/reports`, label: t("nav.reports"), Icon: LineChart },
      { to: `${BASE}/roadmap`, label: t("nav.roadmap"), Icon: RouteIcon },
      { to: `${BASE}/history`, label: t("nav.history"), Icon: History },
    ];
    const footerNav = [
      { to: `${BASE}/settings`, label: t("nav.settings"), Icon: Settings },
      { to: `${BASE}/help`, label: t("nav.help"), Icon: HelpCircle },
    ];
    return {
      nav, footerNav,
      bottomPrimary: [nav[0], nav[3], nav[4]],
      bottomMore: [nav[1], nav[2], nav[5], nav[6], nav[7], nav[8], ...footerNav],
      user: { name: data.guardianName, roleLabel: t("parent.roleLabel"), avatarRole: "parent" },
      notifications: data.notifications.map((n) => ({ id: n.id, unread: n.unread, text: `${t(`notifKind.${n.kind}`, { child: n.childName })} · ${relativeDay(n.at)}` })),
      onLogout: () => { setToken(null); navigate("/login", { replace: true }); },
      onSearch: setQuery,
      searchPlaceholder: t("parent.searchPlaceholder"),
      banner: data.isDemo ? <Alert tone="warning" compact>{t("parent.demoNotice")}</Alert> : undefined,
    };
  }, [data, t, navigate]);

  if (state.status === "loading") return <div className="p-6"><LoadingState /></div>;
  if (state.status === "error" || !cfg || !data) return <div className="p-6"><ErrorState message={state.status === "error" ? state.message : undefined} onRetry={() => setAttempt((a) => a + 1)} /></div>;

  return (
    <ParentDataContext.Provider value={{ data, query }}>
      <Routes>
        <Route element={<PortalLayout cfg={cfg} />}>
          <Route index element={<ParentHome />} />
          <Route path="*" element={<ComingSoon />} />
        </Route>
      </Routes>
    </ParentDataContext.Provider>
  );
}
