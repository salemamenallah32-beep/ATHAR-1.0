import { ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { formatDate } from "../i18n";
import { Avatar } from "./Avatar";
import { ProgressBar } from "./ProgressBar";
import { StatusBadge, type SituationStatus } from "./StatusBadge";

export interface StudentCardData {
  id: string; name: string; school: string; grade: string; status: SituationStatus;
  actionsCompleted: number; actionsTotal: number; updatedAt: string;
}

export function StudentCard({ s, href, onOpen, footer }: { s: StudentCardData; href?: string; onOpen?: (id: string) => void; footer?: React.ReactNode }) {
  const { t } = useTranslation();
  const inner = (
    <>
      <div className="flex items-start gap-3">
        <Avatar name={s.name} role="student" />
        <div className="min-w-0 flex-1">
          <h3 className="truncate text-h3 font-semibold"><bdi>{s.name}</bdi></h3>
          <p className="truncate text-caption text-muted"><bdi>{s.grade}</bdi> · <bdi>{s.school}</bdi></p>
          <div className="mt-1"><StatusBadge status={s.status} /></div>
        </div>
        <ChevronRight aria-hidden="true" className="mt-1 shrink-0 text-muted rtl:rotate-180" size={20} />
      </div>
      <div className="mt-3"><ProgressBar completed={s.actionsCompleted} total={s.actionsTotal} label={t("common.progress")} /></div>
      <p className="mt-2 text-caption text-muted">{t("common.lastUpdate")} : {formatDate(s.updatedAt)}</p>
      {footer}
    </>
  );
  const cls = "block rounded-3xl border border-white bg-white/80 p-5 shadow-soft backdrop-blur-sm transition duration-200 hover:-translate-y-1 hover:border-cerulean hover:shadow-lg";
  return href
    ? <Link to={href} className={cls}>{inner}</Link>
    : <button type="button" onClick={() => onOpen?.(s.id)} className={`${cls} w-full text-start`}>{inner}</button>;
}
