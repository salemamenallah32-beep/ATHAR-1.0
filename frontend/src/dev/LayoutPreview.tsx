/** DEV-ONLY preview of the shared PortalLayout with demo navigation. */
import { Bell, CalendarDays, FileText, FolderOpen, HelpCircle, History, Home, LineChart, MessageSquare, Settings, Users, Route } from "lucide-react";
import { useMemo } from "react";
import { Route as R, Routes } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { demoStudents } from "../mock/demoStudents";
import { Alert } from "../ui/States";
import { PortalLayout, type PortalConfig } from "../ui/PortalLayout";
import { StudentCard } from "../ui/StudentCard";

export function LayoutPreview() {
  const { t } = useTranslation();
  const cfg: PortalConfig = useMemo(() => {
    const p = "/dev/layout";
    const nav = [
      { to: p, label: t("nav.home"), Icon: Home },
      { to: `${p}/children`, label: t("nav.children"), Icon: Users },
      { to: `${p}/notifications`, label: t("nav.notifications"), Icon: Bell, badge: 3 },
      { to: `${p}/messages`, label: t("nav.messages"), Icon: MessageSquare },
      { to: `${p}/appointments`, label: t("nav.appointments"), Icon: CalendarDays },
      { to: `${p}/documents`, label: t("nav.documents"), Icon: FolderOpen },
      { to: `${p}/reports`, label: t("nav.reports"), Icon: LineChart },
      { to: `${p}/roadmap`, label: t("nav.roadmap"), Icon: Route },
      { to: `${p}/history`, label: t("nav.history"), Icon: History },
    ];
    return {
      nav,
      footerNav: [{ to: `${p}/settings`, label: t("nav.settings"), Icon: Settings }, { to: `${p}/help`, label: t("nav.help"), Icon: HelpCircle }],
      bottomPrimary: [nav[0], nav[3], nav[4]],
      bottomMore: [nav[1], nav[2], nav[5], nav[6], nav[7], nav[8]],
      user: { name: "Utilisateur Démo", roleLabel: "Parent (démo)" },
      notifications: [{ id: "n1", text: "Nouveau rapport disponible (démo)", unread: true }, { id: "n2", text: "Rendez-vous demain (démo)", unread: false }],
      onLogout: () => {},
      banner: <Alert tone="warning">{t("common.demoData")}</Alert>,
    };
  }, [t]);
  return (
    <Routes>
      <R element={<PortalLayout cfg={cfg} />}>
        <R index element={
          <div className="space-y-4"><h1 className="text-h1 font-bold"><FileText className="inline" size={22} aria-hidden="true" /> Layout preview</h1>
            <div className="grid gap-3 md:grid-cols-3">{demoStudents.map((s) => <StudentCard key={s.id} s={s} onOpen={() => {}} />)}</div></div>} />
        <R path="*" element={<p>Section de démonstration.</p>} />
      </R>
    </Routes>
  );
}
