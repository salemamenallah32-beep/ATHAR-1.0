import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { HttpError } from "../../api/httpClient";
import { NEEDS_REASON, pendingLock } from "../../api/staffLogic";
import { staffApi, type CaseDetail, type Decision } from "../../api/staffApi";
import { formatDate, relativeDay } from "../../i18n";
import { Button } from "../../ui/Button";
import { TextareaField } from "../../ui/Fields";
import { SectionTitle } from "../../ui/FluidHero";
import { Reveal } from "../../ui/Reveal";
import { Alert, ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";
import { mlApi } from "../../api/mlApi";
import { orchestratorApi, orchestratorEnabled, type MlResult } from "../../api/orchestratorApi";
import { MlScreeningCard } from "./MlScreeningCard";

/** Case file in the v2 fluid style: sections of plain text, the human decision panel at the top when one is due. */
export function StaffCaseDetail() {
  const { caseId = "" } = useParams();
  const { t } = useTranslation();
  const [version, setVersion] = useState(0);
  const state = useAsync(() => staffApi.caseDetail(caseId), [caseId, version]);

  return (
    <div className="px-4 pb-20 pt-8 sm:px-14">
      <Link to="/portal/staff/cases" className="inline-flex min-h-11 items-center text-label font-bold text-cerulean-ink underline">← {t("staff.nav.cases")}</Link>
      {state.status === "loading" && <div className="mt-6"><LoadingState /></div>}
      {state.status === "error" && <div className="mt-6"><ErrorState message={state.message} onRetry={() => setVersion((v) => v + 1)} /></div>}
      {state.status === "ready" && <Detail c={state.data} onDecided={() => setVersion((v) => v + 1)} />}
    </div>
  );
}

function Detail({ c, onDecided }: { c: CaseDetail; onDecided: () => void }) {
  const { t } = useTranslation();
  return (
    <>
      <Reveal>
        <p className="mt-4 text-label font-extrabold uppercase tracking-[0.14em] text-cerulean-ink rtl:tracking-normal">{t(`staff.priority.${c.priority}`)} · {t(`staff.caseStatus.${c.status}`)}</p>
        <h1 className="disp mt-2 text-4xl sm:text-6xl"><bdi>{c.id}</bdi></h1>
        <p className="mt-2 text-lg text-muted"><bdi>{c.student_id}</bdi>{c.student && <> · <bdi>{c.student.grade}</bdi> · <bdi>{c.student.campus}</bdi></>} · {formatDate(c.created_at)}</p>
        {c.summary && <p className="mt-4 max-w-3xl text-xl text-navy/90">{c.summary}</p>}
      </Reveal>

      <DecisionPanel c={c} onDecided={onDecided} />

      <AiPanel caseId={c.id} studentId={c.student_id} />

      {c.classification.length > 0 && (
        <Reveal className="mt-14"><SectionTitle>{t("staff.detail.classification")}</SectionTitle>
          <p className="mt-1 text-caption text-muted">{t("staff.detail.aiEstimate")}</p>
          <ul className="mt-3">{c.classification.map((k, i) => (
            <li key={i} className="border-b border-line py-3"><span className="font-extrabold">{t(`staff.supportClass.${k.support_class}`)}</span> · {Math.round(k.confidence * 100)} %<span className="block text-muted">{k.justification}</span></li>))}</ul>
        </Reveal>)}

      {c.signals.length > 0 && (
        <Reveal className="mt-14"><SectionTitle>{t("staff.detail.signals")}</SectionTitle>
          <ul className="mt-3">{c.signals.map((s) => (
            <li key={s.id} className="border-b border-line py-3">{s.description}{s.value_before != null && s.value_after != null && <span className="ms-2 text-muted">({s.value_before} → {s.value_after})</span>}</li>))}</ul>
        </Reveal>)}

      {c.questionnaires.length > 0 && (
        <Reveal className="mt-14"><SectionTitle>{t("staff.detail.questionnaires")}</SectionTitle>
          <ul className="mt-3">{c.questionnaires.map((q) => (
            <li key={q.id} className="border-b border-line py-4">
              <p className="font-extrabold"><bdi>{q.purpose}</bdi></p>
              <p className="text-caption text-muted">{t(`staff.respondent.${q.respondent_type}`)} · {t(`staff.qStatus.${q.status}`)}</p>
              {q.answers.length > 0 && <dl className="mt-2">{q.questions.map((qq) => {
                const a = q.answers.find((x) => x.question_id === qq.id);
                return a ? <div key={qq.id} className="py-1"><dt className="text-muted">{qq.text}</dt><dd className="font-semibold">{a.dont_know ? t("staff.dontKnow") : a.prefer_not_to_answer ? t("staff.preferNot") : String(a.value ?? "")}</dd></div> : null;
              })}</dl>}
            </li>))}</ul>
        </Reveal>)}

      {c.factors.length > 0 && (
        <Reveal className="mt-14"><SectionTitle>{t("staff.detail.factors")}</SectionTitle>
          <p className="mt-1 text-caption text-muted">{t("staff.detail.noDiagnosis")}</p>
          <ul className="mt-3">{c.factors.map((f) => (
            <li key={f.id} className="flex gap-3 border-b border-line py-3">
              <span aria-hidden="true" className={`mt-2 size-3 shrink-0 rounded-full ${f.status === "confirmed" ? "bg-leaf" : "bg-marigold"}`} />
              <span className="flex-1">{f.description}<span className="block text-caption text-muted">{t(`staff.factorStatus.${f.status}`)}{f.validated ? ` · ${t("staff.detail.validatedByHuman")}` : ""}</span></span>
            </li>))}</ul>
        </Reveal>)}

      {c.plan && <PlanSection c={c} />}

      {c.validations.length > 0 && (
        <Reveal className="mt-14"><SectionTitle>{t("staff.detail.history")}</SectionTitle>
          <ul className="mt-3">{c.validations.map((v) => (
            <li key={v.id} className="border-b border-line py-3"><span className="font-extrabold">{t(`staff.lock.${v.lock}`)}</span> · {t(`staff.decision.${v.decision}`)} · <bdi>{v.reviewer_id}</bdi> · <span className="text-muted">{relativeDay(v.created_at)}</span>
              {v.reason && <span className="block text-muted"><bdi>{v.reason}</bdi></span>}</li>))}</ul>
        </Reveal>)}
    </>
  );
}

function PlanSection({ c }: { c: CaseDetail }) {
  const { t } = useTranslation();
  const p = c.plan!;
  const failed = (p.validation_report.checks ?? []).filter((k) => !k.passed);
  return (
    <Reveal className="mt-14">
      <SectionTitle>{t("staff.detail.plan")}</SectionTitle>
      <p className="mt-1 text-caption text-muted">v{p.version} · {t(`staff.planStatus.${p.status}`)}</p>
      <ul className="mt-3">{p.objectives.map((o, i) => <li key={i} className="border-b border-line py-2">{o}</li>)}</ul>
      <h3 className="mt-6 font-extrabold">{t("staff.detail.actions")}</h3>
      <ul>{p.actions.map((a) => (
        <li key={a.id} className="border-b border-line py-3"><span className="font-semibold"><bdi>{a.title}</bdi></span>
          <span className="block text-caption text-muted">{a.owner_name ? <bdi>{a.owner_name}</bdi> : t("staff.detail.noOwner")}{a.due_date ? ` · ${formatDate(a.due_date)}` : ""} · {t(`staff.actionStatus.${a.status}`)}</span>
          {a.indicator && <span className="block text-caption text-muted">{a.indicator}{a.target ? ` → ${a.target}` : ""}</span>}</li>))}</ul>
      {failed.length > 0 && (
        <div className="mt-6"><h3 className="font-extrabold">{t("staff.detail.validatorFailed")}</h3>
          <ul>{failed.map((k, i) => <li key={i} className="flex gap-3 border-b border-line py-2"><span aria-hidden="true" className="mt-2 size-3 shrink-0 rounded-full bg-raspberry" /><span><span className="font-bold">{k.rule_id}</span> · {k.message}</span></li>)}</ul></div>)}
    </Reveal>
  );
}

function DecisionPanel({ c, onDecided }: { c: CaseDetail; onDecided: () => void }) {
  const { t } = useTranslation();
  const pending = pendingLock(c);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);

  if (!pending) {
    return <p className="mt-8 max-w-2xl text-navy/80">{c.status === "closed" ? t("staff.detail.closedInfo") : t("staff.detail.waiting")}</p>;
  }
  async function decide(decision: Decision, needsReason: boolean) {
    if (needsReason && !reason.trim()) { setMsg({ ok: false, text: t("staff.reasonRequired") }); return; }
    setBusy(true); setMsg(null);
    try {
      const r = await staffApi.decide(c.id, pending!.lock, { decision, target_id: pending!.targetId, reason: reason.trim() });
      setMsg({ ok: true, text: `${t("staff.decided")} : ${t(`staff.caseStatus.${r.new_status}`)}` });
      setReason("");
      onDecided();
    } catch (e) { setMsg({ ok: false, text: e instanceof HttpError || e instanceof Error ? e.message : t("common.errorGeneric") }); }
    finally { setBusy(false); }
  }
  return (
    <section aria-labelledby="decision-h" className="mt-10 max-w-3xl border-s-4 border-marigold ps-5">
      <h2 id="decision-h" className="disp text-3xl">{t("staff.decisionTitle")} · {t(`staff.lock.${pending.lock}`)}</h2>
      <p className="mt-1 text-muted">{t("staff.humanOnly")}</p>
      <div className="mt-4"><TextareaField label={t("staff.reason")} value={reason} onChange={(e) => setReason(e.target.value)} hint={t("staff.reasonHint")} /></div>
      <div className="mt-4 flex flex-wrap gap-3">
        {pending.options.map((o) => {
          const blocked = !!o.blockedBy;
          return (
            <Button key={o.id} variant={o.id === "approve" || o.id === "maintain" ? "primary" : o.id === "reject" || o.id === "close" ? "danger" : "secondary"}
              disabled={busy || blocked} aria-describedby={blocked ? "blocked-why" : undefined}
              onClick={() => decide(o.id, NEEDS_REASON.includes(o.id))}>{t(`staff.decision.${o.id}`)}</Button>);
        })}
      </div>
      {pending.options.some((o) => o.blockedBy) && (
        <p id="blocked-why" className="mt-3 text-label font-semibold text-raspberry-ink">{t("staff.cannotApprove")} {pending.options.find((o) => o.blockedBy)?.blockedBy?.join(", ")}</p>)}
      <div role="status" aria-live="polite" className="mt-3">{msg && <Alert tone={msg.ok ? "info" : "warning"} compact>{msg.text}</Alert>}</div>
    </section>
  );
}

/** ML/DL screening of this student (platform API /ml) and a shortcut to run the case through the multi-agent workflow. */
function AiPanel({ caseId, studentId }: { caseId: string; studentId: string }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [res, setRes] = useState<MlResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  async function screen() {
    setBusy(true); setError(null);
    try { setRes(await mlApi.screenStudent(studentId)); } catch (e) { setError(e instanceof Error ? e.message : String(e)); } finally { setBusy(false); }
  }
  async function workflow() {
    setBusy(true); setError(null);
    const runId = `${caseId}-AI`;
    try { await orchestratorApi.start(runId, studentId); }
    catch (e) { if (!(e instanceof HttpError && e.status === 409)) { setError(e instanceof Error ? e.message : String(e)); setBusy(false); return; } }
    navigate(`/portal/staff/ai/${encodeURIComponent(runId)}`);
  }
  return (
    <Reveal className="mt-14"><SectionTitle>{t("ai.ml.title")}</SectionTitle>
      <div className="mt-3 flex flex-wrap gap-3">
        <Button variant="secondary" disabled={busy} onClick={() => void screen()}>{t("ai.ml.run")}</Button>
        {orchestratorEnabled() && <Button variant="secondary" disabled={busy} onClick={() => void workflow()}>{t("ai.openWorkflow")}</Button>}
      </div>
      {error && <div className="mt-3"><Alert tone="warning">{error}</Alert></div>}
      {res && <div className="mt-4 max-w-2xl"><MlScreeningCard pAbnormal={res.p_abnormal} abnormal={res.abnormal} classes={res.classes}
        note={res.note} modelVersion={res.model_version} indicators={res.indicators} /></div>}
    </Reveal>
  );
}
