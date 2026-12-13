import { Bot, ClipboardList, FileQuestion, FolderOpen, Home } from "lucide-react";
import { useEffect, useMemo } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { currentBackendRole, currentDisplayName, onUnauthorized, setToken } from "../../api/httpClient";
import { isReviewer } from "../../api/staffLogic";
import { RequireRole } from "../../session/RequireRole";
import { PortalLayout, type PortalConfig } from "../../ui/PortalLayout";
import { StaffActions } from "./StaffActions";
import { StaffCaseDetail } from "./StaffCaseDetail";
import { StaffCases } from "./StaffCases";
import { StaffHome } from "./StaffHome";
import { StaffPipeline } from "./StaffPipeline";
import { StaffPipelineRun } from "./StaffPipelineRun";
import { StaffQuestionnaires } from "./StaffQuestionnaires";

const BASE = "/portal/staff";

/**
 * Staff portal (v2 fluid style). The views follow the BACKEND role: case managers and authorised reviewers get the
 * case queue and the four human decisions; teachers and support staff get their own actions and questionnaires.
 * Real backend data only. The backend authorises every call: hiding a view here protects nothing by itself.
 */
export function StaffPortal() {
  return <RequireRole role={["staff", "teacher"]}><StaffPortalInner /></RequireRole>;
}

function StaffPortalInner() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const backendRole = currentBackendRole();
  const reviewer = isReviewer(backendRole);
  useEffect(() => onUnauthorized(() => navigate("/login", { replace: true })), [navigate]);

  const cfg: PortalConfig = useMemo(() => {
    const nav = reviewer
      ? [{ to: BASE, label: t("nav.home"), Icon: Home }, { to: `${BASE}/cases`, label: t("staff.nav.cases"), Icon: FolderOpen },
         { to: `${BASE}/ai`, label: t("ai.nav"), Icon: Bot }]
      : [{ to: BASE, label: t("nav.home"), Icon: Home }, { to: `${BASE}/actions`, label: t("staff.nav.actions"), Icon: ClipboardList },
         { to: `${BASE}/questionnaires`, label: t("staff.nav.questionnaires"), Icon: FileQuestion }];
    return {
      nav, bottomPrimary: nav, bottomMore: [],
      user: { name: currentDisplayName(), roleLabel: backendRole ? t(`role.${backendRole}`) : "", avatarRole: backendRole === "teacher" ? "teacher" : "staff" },
      notifications: [],
      onLogout: () => { setToken(null); navigate("/login", { replace: true }); },
    };
  }, [t, navigate, reviewer, backendRole]);

  return (
    <Routes>
      <Route element={<PortalLayout cfg={cfg} />}>
        <Route index element={<StaffHome reviewer={reviewer} />} />
        {reviewer && <Route path="cases" element={<StaffCases />} />}
        {reviewer && <Route path="cases/:caseId" element={<StaffCaseDetail />} />}
        {reviewer && <Route path="ai" element={<StaffPipeline />} />}
        {reviewer && <Route path="ai/:caseId" element={<StaffPipelineRun />} />}
        {!reviewer && <Route path="actions" element={<StaffActions />} />}
        {!reviewer && <Route path="questionnaires" element={<StaffQuestionnaires />} />}
        <Route path="*" element={<Navigate to={BASE} replace />} />
      </Route>
    </Routes>
  );
}
