import { Home, Users } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { Route, Routes, useNavigate } from "react-router-dom";
import { api } from "../../api/client";
import type { AdminOverview } from "../../api/adminData";
import { currentDisplayName, onUnauthorized, setToken } from "../../api/httpClient";
import { PortalLayout, type PortalConfig } from "../../ui/PortalLayout";
import { Alert, ErrorState, LoadingState } from "../../ui/States";
import { RequireRole } from "../../session/RequireRole";
import { AdminAccounts } from "./AdminAccounts";
import { AdminHome } from "./AdminHome";
import { AdminDataContext } from "./context";

const BASE = "/portal/admin";

/**
 * Administration portal (v2 fluid style). Real backend data only: without VITE_API_URL the overview fails and the
 * page says so instead of showing invented numbers. Access requires a backend-verified `admin` login.
 */
export function AdminPortal() {
  return <RequireRole role="admin"><AdminPortalInner /></RequireRole>;
}

function AdminPortalInner() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [data, setData] = useState<AdminOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [query, setQuery] = useState("");

  useEffect(() => onUnauthorized(() => navigate("/login", { replace: true })), [navigate]);   // token expired
  useEffect(() => {
    let live = true;
    api.getAdminOverview().then((d) => { if (live) { setData(d); setError(null); } },
      (e: unknown) => { if (live) setError(e instanceof Error ? e.message : t("common.errorGeneric")); });
    return () => { live = false; };
  }, [attempt, t]);

  const setUserActive = useCallback(async (id: string, active: boolean) => {
    await api.setUserActive(id, active);
    setData(await api.getAdminOverview());           // refresh silently: counts and lists stay consistent
  }, []);

  const cfg: PortalConfig = useMemo(() => {
    const nav = [{ to: BASE, label: t("nav.home"), Icon: Home }, { to: `${BASE}/accounts`, label: t("nav.accounts"), Icon: Users }];
    return {
      nav, bottomPrimary: nav, bottomMore: [],
      user: { name: currentDisplayName(), roleLabel: t("admin.roleLabel"), avatarRole: "staff" },
      notifications: [],
      onLogout: () => { setToken(null); navigate("/login", { replace: true }); },
      onSearch: setQuery, searchPlaceholder: t("admin.searchPlaceholder"),
      banner: <Alert tone="info" compact>{t("admin.aggregateOnly")}</Alert>,
    };
  }, [t, navigate]);

  if (error) return <div className="p-6"><ErrorState message={error} onRetry={() => { setError(null); setAttempt((a) => a + 1); }} /></div>;
  if (!data) return <div className="p-6"><LoadingState /></div>;

  return (
    <AdminDataContext.Provider value={{ data, query, setUserActive }}>
      <Routes>
        <Route element={<PortalLayout cfg={cfg} />}>
          <Route index element={<AdminHome />} />
          <Route path="accounts" element={<AdminAccounts />} />
          <Route path="*" element={<AdminHome />} />
        </Route>
      </Routes>
    </AdminDataContext.Provider>
  );
}
