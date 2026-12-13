import { useState } from "react";
import { useTranslation } from "react-i18next";
import { HttpError } from "../../api/httpClient";
import { isOverdue } from "../../api/staffLogic";
import { staffApi, type ActionStatus } from "../../api/staffApi";
import { formatDate, relativeDay } from "../../i18n";
import { SelectField } from "../../ui/Fields";
import { Reveal } from "../../ui/Reveal";
import { Alert, EmptyState, ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";

const STATUSES: ActionStatus[] = ["not_started", "in_progress", "completed", "delayed", "not_available", "cancelled"];

/** My actions (from approved plans only). Updating a status is the real PATCH; progress is recorded, never predicted. */
export function StaffActions() {
  const { t } = useTranslation();
  const [version, setVersion] = useState(0);
  const state = useAsync(() => staffApi.myActions(), [version]);
  const [note, setNote] = useState<{ ok: boolean; text: string } | null>(null);

  async function change(id: number, status: ActionStatus) {
    setNote(null);
    try { await staffApi.updateAction(id, status); setNote({ ok: true, text: t("staff.updated") }); setVersion((v) => v + 1); }
    catch (e) { setNote({ ok: false, text: e instanceof HttpError || e instanceof Error ? e.message : t("common.errorGeneric") }); }
  }
  return (
    <div className="px-4 pb-16 pt-10 sm:px-14">
      <Reveal><h1 className="disp text-4xl sm:text-6xl"><span className="bg-[linear-gradient(transparent_55%,var(--color-marigold)_55%)] px-1">{t("staff.nav.actions")}</span></h1></Reveal>
      <p className="mt-4 max-w-2xl text-lg text-navy/85">{t("staff.actionsSubtitle")}</p>
      <div role="status" aria-live="polite" className="mt-4">{note && <Alert tone={note.ok ? "info" : "warning"} compact>{note.text}</Alert>}</div>
      {state.status === "loading" && <div className="mt-6"><LoadingState /></div>}
      {state.status === "error" && <div className="mt-6"><ErrorState message={state.message} onRetry={() => setVersion((v) => v + 1)} /></div>}
      {state.status === "ready" && (state.data.length === 0 ? <EmptyState title={t("staff.noActions")} /> : (
        <ul className="mt-4">{state.data.map((a) => (
          <li key={a.id} className="flex flex-wrap items-center gap-4 border-b border-line py-5">
            <span aria-hidden="true" className={`size-4 shrink-0 rounded-full ${isOverdue(a) ? "bg-raspberry" : a.status === "completed" ? "bg-leaf" : "bg-cerulean"}`} />
            <div className="min-w-0 flex-1">
              <p className="font-extrabold"><bdi>{a.title}</bdi></p>
              <p className="text-caption text-muted"><bdi>{a.case_id}</bdi>{a.due_date ? ` · ${formatDate(a.due_date)}` : ""}{isOverdue(a) ? <span className="ms-2 font-extrabold text-raspberry-ink">{relativeDay(a.due_date!)}</span> : null}</p>
              {a.indicator && <p className="text-caption text-muted">{a.indicator}{a.target ? ` → ${a.target}` : ""}</p>}
            </div>
            <div className="w-48"><SelectField label={t("staff.statusLabel")} value={a.status} onChange={(e) => change(a.id, e.target.value as ActionStatus)}>
              {STATUSES.map((s) => <option key={s} value={s}>{t(`staff.actionStatus.${s}`)}</option>)}</SelectField></div>
          </li>))}</ul>))}
    </div>
  );
}
