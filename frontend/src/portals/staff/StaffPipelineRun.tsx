import { useState, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router-dom";
import { HttpError } from "../../api/httpClient";
import { orchestratorApi, type CaseView, type OrchestratorState } from "../../api/orchestratorApi";
import { Button } from "../../ui/Button";
import { SelectField, TextareaField, TextField } from "../../ui/Fields";
import { SectionTitle } from "../../ui/FluidHero";
import { Reveal } from "../../ui/Reveal";
import { Alert, ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";
import { MlScreeningCard } from "./MlScreeningCard";

/** Actions that need an edited payload (surveys, barrier report, plan): done in the case file, not offered here. */
const EDIT_ACTIONS = new Set(["edit", "correct", "modify"]);
const NEEDS_COMMENT = new Set(["reject", "request_more", "adapt", "reassess", "close"]);
const ACTION_STATUSES = ["done", "in_progress", "planned", "delayed", "not_available", "cancelled"];

/** One orchestrator run: what the agents produced so far and the human step it is waiting on. */
export function StaffPipelineRun() {
  const { caseId = "" } = useParams();
  const { t } = useTranslation();
  const [version, setVersion] = useState(0);
  const [view, setView] = useState<CaseView | null>(null);
  const state = useAsync(() => orchestratorApi.get(caseId), [caseId, version]);
  const current = view ?? (state.status === "ready" ? state.data : null);

  return (
    <div className="px-4 pb-20 pt-8 sm:px-14">
      <Link to="/portal/staff/ai" className="inline-flex min-h-11 items-center text-label font-bold text-cerulean-ink underline">← {t("ai.back")}</Link>
      {state.status === "loading" && !current && <div className="mt-6"><LoadingState /></div>}
      {state.status === "error" && <div className="mt-6"><ErrorState message={state.message} onRetry={() => setVersion((v) => v + 1)} /></div>}
      {current && <Run v={current} onUpdate={setView} />}
    </div>
  );
}

function Run({ v, onUpdate }: { v: CaseView; onUpdate: (v: CaseView) => void }) {
  const { t } = useTranslation();
  const s = v.state;
  const ml = s.situation_report?.ml;
  return (
    <>
      <Reveal>
        <p className="mt-4 text-label font-extrabold uppercase tracking-[0.14em] text-cerulean-ink rtl:tracking-normal">{t("ai.step")} · {t(`ai.screen.${v.screen}`)}</p>
        <h1 className="disp mt-2 text-4xl sm:text-6xl"><bdi>{v.case_id}</bdi></h1>
        {ml?.student_id && <p className="mt-2 text-lg text-muted"><bdi>{ml.student_id}</bdi></p>}
      </Reveal>
      {v.fallbacks.length > 0 && <div className="mt-4"><Alert tone="warning">{t("ai.fallback")} : {v.fallbacks.map((f) => f.agent).join(", ")}</Alert></div>}

      <Decision v={v} onUpdate={onUpdate} />

      {ml && (
        <Section title={t("ai.ml.title")}>
          <MlScreeningCard pAbnormal={ml.p_abnormal} abnormal={!!s.situation_report?.signal_detected} classes={ml.classes}
            note={ml.note} modelVersion={ml.model_version} indicators={s.situation_report?.indicators} source={ml.data_source} />
        </Section>)}
      {s.barrier_report && <Barriers s={s} />}
      {s.plan && <PlanView s={s} />}
      {s.progress_report && (
        <Section title={t("ai.progress")}>
          <p><b>{t("ai.proposal")} :</b> {t(`ai.action.${s.progress_report.proposal}`)} · {s.progress_report.actions_done}</p>
          <p className="mt-2 text-navy/85">{s.progress_report.summary}</p>
          {(s.progress_report.reasons ?? []).map((r, i) => <p key={i} className="text-caption text-muted">• {r}</p>)}
          {(s.progress_report.alerts ?? []).map((r, i) => <p key={`a${i}`} className="text-caption text-raspberry-ink">⚠ {r}</p>)}
        </Section>)}
      <Section title={t("ai.audit")}>
        <ol className="text-caption">
          {(s.audit ?? []).map((a, i) => (
            <li key={i} className="border-b border-line py-2"><span className="font-bold">{a.node}</span> · {a.actor} · <span className="text-muted">{a.ts.slice(0, 19).replace("T", " ")}</span></li>))}
        </ol>
      </Section>
    </>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return <Reveal className="mt-12"><SectionTitle>{title}</SectionTitle><div className="mt-3">{children}</div></Reveal>;
}

function Barriers({ s }: { s: OrchestratorState }) {
  const { t } = useTranslation();
  const b = s.barrier_report!;
  return (
    <Section title={t("ai.confirmed")}>
      <ul>{b.confirmed.map((c, i) => <li key={i} className="border-b border-line py-2"><b>{c.factor}</b> · <span className="text-muted">{c.source}</span>{c.evidence && <span className="block text-caption">{c.evidence}</span>}</li>)}</ul>
      {b.hypotheses.length > 0 && <><p className="mt-4 font-extrabold">{t("ai.hypotheses")}</p>
        <ul>{b.hypotheses.map((h, i) => <li key={i} className="py-1">{h.factor} — <span className="text-muted">{h.reason}</span></li>)}</ul></>}
      {b.unknown.length > 0 && <p className="mt-3 text-caption text-muted">{t("ai.unknown")} : {b.unknown.join(" · ")}</p>}
      {b.confidence && <p className="mt-2 text-caption">{t("ai.confidence")} : <b>{b.confidence}</b>{b.method && <span className="text-muted"> · {b.method}</span>}</p>}
    </Section>
  );
}

function PlanView({ s }: { s: OrchestratorState }) {
  const { t } = useTranslation();
  const p = s.plan!;
  return (
    <>
      <Section title={t("ai.plan")}>
        {p.summary && <p className="text-navy/85">{p.summary}{p.source && <span className="text-caption text-muted"> ({p.source})</span>}</p>}
        <ul className="mt-3">{p.objectives.map((o, i) => <li key={i} className="py-1">◦ {o}</li>)}</ul>
        <ul className="mt-3">{p.actions.map((a) => (
          <li key={a.id} className="border-b border-line py-3"><b><bdi>{a.id}</bdi></b> · {a.what}
            <span className="block text-caption text-muted">{t("ai.owner")} : {a.owner ?? "—"} · {t("ai.due")} : {a.due ?? "—"} · {t("ai.criterion")} : <bdi>{a.success_criteria ?? "—"}</bdi></span></li>))}</ul>
      </Section>
      {(s.matches?.length || s.unmet_needs?.length) ? (
        <Section title={t("ai.resources")}>
          <ul>{(s.matches ?? []).map((m) => (
            <li key={m.resource_id + (m.name)} className="border-b border-line py-2"><b>{m.name}</b> <span className="text-muted">· {m.resource_id}{m.score != null && ` · ${Math.round(m.score * 100)} %`}</span>
              {m.access_conditions && <span className="block text-caption">{m.access_conditions}</span>}</li>))}</ul>
          {(s.unmet_needs ?? []).length > 0 && <p className="mt-3 text-caption text-raspberry-ink">{t("ai.unmet")} : {s.unmet_needs!.join(" · ")}</p>}
        </Section>) : null}
      {s.validation && (
        <Section title={t("ai.validation")}>
          {s.validation.passed ? <p className="text-leaf-ink">{t("ai.passed")}</p>
            : <ul>{s.validation.issues.map((i, k) => <li key={k} className="text-raspberry-ink">• {i}</li>)}</ul>}
        </Section>)}
    </>
  );
}

/** The panel for the step the graph is paused on. */
function Decision({ v, onUpdate }: { v: CaseView; onUpdate: (v: CaseView) => void }) {
  const { t } = useTranslation();
  const [comment, setComment] = useState("");
  const [answers, setAnswers] = useState<Record<string, Record<string, string>>>({});
  const [att, setAtt] = useState(String(v.state.situation_report?.indicators?.attendance_rate ?? 90));
  const [math, setMath] = useState(String(v.state.situation_report?.indicators?.math_score ?? 10));
  const [statuses, setStatuses] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const escalated = v.screen === "plan_approval" && v.payload?.escalated === true;

  if (v.screen === "closed") return <div className="mt-8"><Alert>{t("ai.closedMsg")}</Alert></div>;

  async function send(body: Record<string, unknown>) {
    setBusy(true); setError(null);
    try { onUpdate(await orchestratorApi.resume(v.case_id, body)); setComment(""); setAnswers({}); }
    catch (e) { setError(e instanceof HttpError ? e.message : String(e)); }
    finally { setBusy(false); }
  }

  function decide(action: string) {
    if ((NEEDS_COMMENT.has(action) || (escalated && action === "approve")) && !comment.trim()) { setError(t("ai.commentRequired")); return; }
    void send({ action, ...(comment.trim() ? { comment: comment.trim() } : {}) });
  }

  const box = "mt-8 rounded-3xl border-2 border-marigold bg-surface p-6";
  if (v.screen === "survey_responses") {
    const surveys = v.state.surveys ?? [];
    const body = () => Object.fromEntries(Object.entries(answers)
      .map(([who, qa]) => [who, Object.fromEntries(Object.entries(qa).filter(([, a]) => a.trim()))])
      .filter(([, qa]) => Object.keys(qa as object).length > 0));
    return (
      <section className={box} aria-label={t("ai.screen.survey_responses")}>
        <SectionTitle mark={false} className="text-2xl">{t("ai.screen.survey_responses")}</SectionTitle>
        {surveys.map((sv) => (
          <fieldset key={sv.to} className="mt-5"><legend className="font-extrabold">{t("ai.answersFor", { who: t(`ai.who.${sv.to}`) })}</legend>
            {sv.questions.map((q, i) => (
              <TextareaField key={i} label={q} rows={2} value={answers[sv.to]?.[`Q${i + 1} ${q}`] ?? ""}
                onChange={(e) => setAnswers((a) => ({ ...a, [sv.to]: { ...a[sv.to], [`Q${i + 1} ${q}`]: e.target.value } }))} />))}
          </fieldset>))}
        {error && <div className="mt-3"><Alert tone="warning">{error}</Alert></div>}
        <Button className="mt-5" disabled={busy || Object.keys(body()).length === 0} onClick={() => void send(body())}>{t("ai.sendAnswers")}</Button>
      </section>);
  }
  if (v.screen === "followup_data") {
    const acts = v.state.plan?.actions ?? [];
    return (
      <section className={box} aria-label={t("ai.followup")}>
        <SectionTitle mark={false} className="text-2xl">{t("ai.followup")}</SectionTitle>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <TextField label={`${t("ai.ml.attendance")} (%)`} type="number" min={0} max={100} value={att} onChange={(e) => setAtt(e.target.value)} />
          <TextField label={`${t("ai.ml.math")} (/20)`} type="number" min={0} max={20} step={0.5} value={math} onChange={(e) => setMath(e.target.value)} />
        </div>
        <p className="mt-4 font-extrabold">{t("ai.actionStatus")}</p>
        {acts.map((a) => (
          <SelectField key={a.id} label={`${a.id} · ${a.what}`} value={statuses[a.id] ?? "in_progress"} onChange={(e) => setStatuses((s) => ({ ...s, [a.id]: e.target.value }))}>
            {ACTION_STATUSES.map((st) => <option key={st} value={st}>{st}</option>)}
          </SelectField>))}
        {error && <div className="mt-3"><Alert tone="warning">{error}</Alert></div>}
        <Button className="mt-5" disabled={busy} onClick={() => void send({
          indicators: { attendance_rate: Number(att), math_score: Number(math) },
          actions: acts.map((a) => ({ id: a.id, status: statuses[a.id] ?? "in_progress" })) })}>{t("ai.sendFollowup")}</Button>
      </section>);
  }
  // the four locks
  const surveys = v.screen === "survey_review" ? v.state.surveys ?? [] : [];
  return (
    <section className={box} aria-label={t(`ai.screen.${v.screen}`)}>
      <SectionTitle mark={false} className="text-2xl">{t(`ai.screen.${v.screen}`)}</SectionTitle>
      {escalated && <div className="mt-3"><Alert tone="warning">{t("ai.escalated")}</Alert></div>}
      {surveys.map((sv) => (
        <div key={sv.to} className="mt-4"><p className="font-extrabold">{t(`ai.who.${sv.to}`)}</p>
          <ul>{sv.questions.map((q, i) => <li key={i} className="py-1">• {q}</li>)}</ul></div>))}
      <div className="mt-4"><TextareaField label={t("ai.comment")} rows={2} value={comment} onChange={(e) => setComment(e.target.value)} /></div>
      {error && <div className="mt-3"><Alert tone="warning">{error}</Alert></div>}
      <div className="mt-4 flex flex-wrap gap-3">
        {v.allowed_actions.filter((a) => !EDIT_ACTIONS.has(a)).map((a) => (
          <Button key={a} variant={a === "reject" ? "danger" : a === "approve" || a === "validate" ? "primary" : "secondary"} disabled={busy} onClick={() => decide(a)}>{t(`ai.action.${a}`)}</Button>))}
      </div>
    </section>);
}
