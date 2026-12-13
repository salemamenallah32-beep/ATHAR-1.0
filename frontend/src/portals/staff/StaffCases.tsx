import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { byPriority } from "../../api/staffLogic";
import { staffApi } from "../../api/staffApi";
import { relativeDay } from "../../i18n";
import { SectionTitle } from "../../ui/FluidHero";
import { Reveal } from "../../ui/Reveal";
import { EmptyState, ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";

const DOT = { urgent: "bg-raspberry", high: "bg-marigold", medium: "bg-cerulean", low: "bg-leaf" } as const;

/** Case queue: plain rows, most urgent first. Names never appear: only the pseudonymous student id. */
export function StaffCases() {
  const { t } = useTranslation();
  const state = useAsync(() => staffApi.myCases(), []);
  return (
    <div className="px-4 pb-16 pt-10 sm:px-14">
      <Reveal><h1 className="disp text-4xl sm:text-6xl"><span className="bg-[linear-gradient(transparent_55%,var(--color-marigold)_55%)] px-1">{t("staff.nav.cases")}</span></h1></Reveal>
      <p className="mt-4 max-w-2xl text-lg text-navy/85">{t("staff.casesSubtitle")}</p>
      {state.status === "loading" && <div className="mt-8"><LoadingState /></div>}
      {state.status === "error" && <div className="mt-8"><ErrorState message={state.message} /></div>}
      {state.status === "ready" && (state.data.length === 0 ? <EmptyState title={t("staff.noCases")} /> : (
        <ul className="mt-6" aria-label={t("staff.nav.cases")}>
          {byPriority(state.data).map((c, i) => (
            <li key={c.id}>
              <Reveal delay={Math.min(i, 6) * 40}>
                <Link to={`/portal/staff/cases/${c.id}`} className="flex flex-wrap items-start gap-4 border-b border-line py-5 hover:bg-cerulean-tint/40">
                  <span aria-hidden="true" className={`mt-2 size-4 shrink-0 rounded-full ${DOT[c.priority]}`} />
                  <span className="min-w-0 flex-1">
                    <span className="disp block text-2xl !leading-snug"><bdi>{c.id}</bdi> <span className="text-muted">· <bdi>{c.student_id}</bdi></span></span>
                    <span className="mt-1 block text-navy/85">{c.summary || c.opening_reason}</span>
                    <span className="mt-1 block text-caption text-muted">{c.support_classes.map((s) => t(`staff.supportClass.${s}`)).join(" · ")}</span>
                  </span>
                  <span className="shrink-0 text-end">
                    <span className="block text-label font-extrabold">{t(`staff.caseStatus.${c.status}`)}</span>
                    <span className="block text-caption font-bold text-muted">{t(`staff.priority.${c.priority}`)}</span>
                    <span className="block text-caption text-muted">{relativeDay(c.updated_at)}</span>
                  </span>
                </Link>
              </Reveal>
            </li>))}
        </ul>))}
      <SectionTitle mark={false} className="sr-only">{t("staff.nav.cases")}</SectionTitle>
    </div>
  );
}
