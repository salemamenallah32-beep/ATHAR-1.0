import { useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import { HttpError } from "../../api/httpClient";
import { orchestratorApi, orchestratorEnabled } from "../../api/orchestratorApi";
import { Button } from "../../ui/Button";
import { TextField } from "../../ui/Fields";
import { SectionTitle } from "../../ui/FluidHero";
import { Reveal } from "../../ui/Reveal";
import { Alert, EmptyState, ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";

const newId = () => `RUN-${new Date().toISOString().slice(0, 10).replace(/-/g, "")}-${Math.floor(Math.random() * 9000 + 1000)}`;

/** Multi-agent workflow (orchestrator service): start a run and see every run with the step it waits on. */
export function StaffPipeline() {
  const { t } = useTranslation();
  if (!orchestratorEnabled()) return <div className="px-4 pt-10 sm:px-14"><Alert tone="warning">{t("ai.disabled")}</Alert></div>;
  return <PipelineInner />;
}

function PipelineInner() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [version, setVersion] = useState(0);
  const runs = useAsync(() => orchestratorApi.list(), [version]);
  const agents = useAsync(() => orchestratorApi.agents(), []);
  const [caseId, setCaseId] = useState(newId);
  const [studentId, setStudentId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      const v = await orchestratorApi.start(caseId.trim(), studentId.trim() || undefined);
      navigate(`/portal/staff/ai/${encodeURIComponent(v.case_id)}`);
    } catch (err) {
      setError(err instanceof HttpError ? err.message : String(err));
      setVersion((x) => x + 1);
    } finally { setBusy(false); }
  }

  return (
    <div className="px-4 pb-16 pt-10 sm:px-14">
      <Reveal><h1 className="disp text-4xl sm:text-6xl">{t("ai.title")}</h1></Reveal>
      <p className="mt-4 max-w-3xl text-lg text-navy/85">{t("ai.subtitle")}</p>

      {agents.status === "ready" && (
        <p className="mt-4 text-caption text-muted">{t("ai.agents")} : {Object.entries(agents.data).map(([k, v]) => `${k} (${t(`ai.${v}`)})`).join(" · ")}</p>)}

      <form onSubmit={submit} className="mt-8 grid max-w-3xl gap-4 rounded-3xl border border-line bg-surface p-6">
        <SectionTitle mark={false} className="text-2xl">{t("ai.start")}</SectionTitle>
        <TextField label={t("ai.caseId")} value={caseId} onChange={(e) => setCaseId(e.target.value)} required />
        <TextField label={t("ai.studentId")} hint={t("ai.studentHint")} value={studentId} onChange={(e) => setStudentId(e.target.value)} />
        {error && <Alert tone="warning">{error}</Alert>}
        <div><Button type="submit" disabled={busy || !caseId.trim()}>{t("ai.launch")}</Button></div>
      </form>

      <SectionTitle className="mt-14 text-3xl">{t("ai.runs")}</SectionTitle>
      {runs.status === "loading" && <LoadingState />}
      {runs.status === "error" && <ErrorState message={runs.message} onRetry={() => setVersion((x) => x + 1)} />}
      {runs.status === "ready" && (runs.data.length === 0 ? <EmptyState title={t("ai.noRuns")} /> : (
        <ul className="mt-4">
          {[...runs.data].reverse().map((r) => (
            <li key={r.case_id}>
              <Link to={`/portal/staff/ai/${encodeURIComponent(r.case_id)}`} className="flex flex-wrap items-center gap-4 border-b border-line py-4 hover:bg-cerulean-tint/40">
                <span className="min-w-0 flex-1">
                  <span className="disp block text-xl"><bdi>{r.case_id}</bdi>{r.student_id && <span className="text-muted"> · <bdi>{r.student_id}</bdi></span>}</span>
                  {r.fallbacks > 0 && <span className="text-caption text-raspberry-ink">{t("ai.fallback")}</span>}
                </span>
                <span className="text-label font-extrabold">{t(`ai.screen.${r.screen}`)}</span>
              </Link>
            </li>))}
        </ul>))}
    </div>
  );
}
