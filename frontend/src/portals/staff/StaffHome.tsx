import { useMemo } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { currentBackendRole, currentDisplayName } from "../../api/httpClient";
import { byPriority, isOverdue } from "../../api/staffLogic";
import { staffApi } from "../../api/staffApi";
import { relativeDay } from "../../i18n";
import { FluidHero, SectionTitle } from "../../ui/FluidHero";
import { FluidStats } from "../../ui/FluidStats";
import { Reveal } from "../../ui/Reveal";
import { ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";

const BASE = "/portal/staff";

export function StaffHome({ reviewer }: { reviewer: boolean }) {
  const { t } = useTranslation();
  const backendRole = currentBackendRole();
  return (
    <div className="overflow-x-clip">
      <FluidHero eyebrow={backendRole ? t(`role.${backendRole}`) : ""} prefix={t("staff.greetingPrefix")} name={currentDisplayName()}
        text={reviewer ? t("staff.welcomeReviewer") : t("staff.welcomeDoer")}
        cta={reviewer ? { to: `${BASE}/cases`, label: t("staff.seeCases") } : { to: `${BASE}/actions`, label: t("staff.seeActions") }} />
      {reviewer ? <ReviewerSections /> : <DoerSections />}
    </div>
  );
}

function Loading({ state, children }: { state: ReturnType<typeof useAsync>; children: React.ReactNode }) {
  if (state.status === "loading") return <div className="px-4 py-10 sm:px-14"><LoadingState /></div>;
  if (state.status === "error") return <div className="px-4 py-10 sm:px-14"><ErrorState message={state.message} /></div>;
  return <>{children}</>;
}

function ReviewerSections() {
  const { t } = useTranslation();
  const state = useAsync(async () => {
    const [cases, summary, alerts] = await Promise.all([staffApi.myCases(), staffApi.summary(), staffApi.alerts()]);
    return { cases, summary, alerts };
  }, []);
  return (
    <Loading state={state}>
      {state.status === "ready" && (() => {
        const { cases, summary, alerts } = state.data;
        const mine = new Set(cases.map((c) => c.id));
        const toDecide = summary.pending_locks.filter((p) => mine.has(p.case_id));
        const urgent = cases.filter((c) => c.priority === "urgent");
        const overdue = alerts.overdue_actions.filter((o) => mine.has(o.case_id));
        return (
          <>
            <FluidStats label={t("staff.summary")} items={[
              { n: cases.length, label: t("staff.openCases"), tone: "cerulean" },
              { n: toDecide.length, label: t("staff.toDecide"), tone: "marigold" },
              { n: urgent.length, label: t("staff.urgentCases"), tone: "raspberry" }]} />
            <section className="grid gap-14 px-4 py-16 sm:px-14 lg:grid-cols-2 lg:gap-20">
              <Reveal>
                <SectionTitle>{t("staff.toDecideTitle")}</SectionTitle>
                {toDecide.length === 0 ? <p className="mt-4 text-muted">{t("staff.nothingToDecide")}</p> : (
                  <ul className="mt-3">{byPriority(toDecide).map((p) => (
                    <li key={p.case_id}><Link to={`${BASE}/cases/${p.case_id}`} className="flex min-h-12 items-center gap-3 border-b border-line py-3 hover:bg-cerulean-tint/50">
                      <span aria-hidden="true" className="size-3 shrink-0 rounded-full bg-marigold" />
                      <span className="flex-1"><bdi>{p.case_id}</bdi> · {t(`staff.lock.${p.lock}`)}</span>
                      <span className="shrink-0 text-caption font-bold text-muted">{t(`staff.priority.${p.priority}`)}</span>
                    </Link></li>))}</ul>)}
              </Reveal>
              <Reveal delay={120}>
                <SectionTitle mark={false}>{t("staff.overdueTitle")}</SectionTitle>
                {overdue.length === 0 ? <p className="mt-4 text-muted">{t("staff.noOverdue")}</p> : (
                  <ul className="mt-3">{overdue.slice(0, 6).map((o) => (
                    <li key={o.action_id}><Link to={`${BASE}/cases/${o.case_id}`} className="flex min-h-12 items-start gap-3 border-b border-line py-3 hover:bg-cerulean-tint/50">
                      <span aria-hidden="true" className="mt-2 size-3 shrink-0 rounded-full bg-raspberry" />
                      <span className="flex-1"><bdi>{o.title}</bdi><span className="block text-caption text-muted"><bdi>{o.case_id}</bdi>{o.owner ? <> · <bdi>{o.owner}</bdi></> : null}</span></span>
                      <span className="shrink-0 text-caption font-extrabold text-raspberry-ink">{relativeDay(o.due_date)}</span>
                    </Link></li>))}</ul>)}
              </Reveal>
            </section>
          </>
        );
      })()}
    </Loading>
  );
}

function DoerSections() {
  const { t } = useTranslation();
  const state = useAsync(async () => {
    const [actions, questionnaires] = await Promise.all([staffApi.myActions(), staffApi.myQuestionnaires()]);
    return { actions, questionnaires };
  }, []);
  const rows = useMemo(() => (state.status === "ready" ? state.data : null), [state]);
  return (
    <Loading state={state}>
      {rows && (() => {
        const open = rows.actions.filter((a) => a.status !== "completed" && a.status !== "cancelled");
        const late = rows.actions.filter((a) => isOverdue(a));
        return (
          <>
            <FluidStats label={t("staff.summary")} items={[
              { n: open.length, label: t("staff.myActions"), tone: "cerulean" },
              { n: late.length, label: t("staff.late"), tone: "raspberry" },
              { n: rows.questionnaires.length, label: t("staff.toAnswer"), tone: "marigold" }]} />
            <section className="grid gap-14 px-4 py-16 sm:px-14 lg:grid-cols-2 lg:gap-20">
              <Reveal>
                <SectionTitle>{t("staff.nav.actions")}</SectionTitle>
                {open.length === 0 ? <p className="mt-4 text-muted">{t("staff.noActions")}</p> : (
                  <ul className="mt-3">{open.slice(0, 6).map((a) => (
                    <li key={a.id}><Link to={`${BASE}/actions`} className="flex min-h-12 items-start gap-3 border-b border-line py-3 hover:bg-cerulean-tint/50">
                      <span aria-hidden="true" className={`mt-2 size-3 shrink-0 rounded-full ${isOverdue(a) ? "bg-raspberry" : "bg-cerulean"}`} />
                      <span className="flex-1"><bdi>{a.title}</bdi></span>
                      {a.due_date && <span className={`shrink-0 text-caption font-extrabold ${isOverdue(a) ? "text-raspberry-ink" : "text-muted"}`}>{relativeDay(a.due_date)}</span>}
                    </Link></li>))}</ul>)}
              </Reveal>
              <Reveal delay={120}>
                <SectionTitle mark={false}>{t("staff.nav.questionnaires")}</SectionTitle>
                {rows.questionnaires.length === 0 ? <p className="mt-4 text-muted">{t("staff.noQuestionnaires")}</p> : (
                  <ul className="mt-3">{rows.questionnaires.map((q) => (
                    <li key={q.id}><Link to={`${BASE}/questionnaires`} className="flex min-h-12 items-start gap-3 border-b border-line py-3 hover:bg-cerulean-tint/50">
                      <span aria-hidden="true" className="mt-2 size-3 shrink-0 rounded-full bg-marigold" />
                      <span className="flex-1"><bdi>{q.purpose}</bdi><span className="block text-caption text-muted"><bdi>{q.case_id}</bdi></span></span>
                    </Link></li>))}</ul>)}
              </Reveal>
            </section>
          </>
        );
      })()}
    </Loading>
  );
}
