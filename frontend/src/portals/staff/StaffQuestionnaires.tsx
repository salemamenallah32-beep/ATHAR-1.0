import { useState } from "react";
import { useTranslation } from "react-i18next";
import { currentUserId, HttpError } from "../../api/httpClient";
import { staffApi, type MyQuestionnaire, type Question } from "../../api/staffApi";
import { Button } from "../../ui/Button";
import { SelectField, TextField } from "../../ui/Fields";
import { Reveal } from "../../ui/Reveal";
import { Alert, EmptyState, ErrorState, LoadingState } from "../../ui/States";
import { useAsync } from "../../useAsync";

type Value = { value: string; dont_know?: boolean; prefer_not_to_answer?: boolean };
const DK = "__dk", PN = "__pn";

/** Questionnaires addressed to me. Answers are DATA sent to the backend; "I don't know" and "prefer not to say" are real answers. */
export function StaffQuestionnaires() {
  const { t } = useTranslation();
  const [version, setVersion] = useState(0);
  const state = useAsync(() => staffApi.myQuestionnaires(), [version]);
  return (
    <div className="px-4 pb-16 pt-10 sm:px-14">
      <Reveal><h1 className="disp text-4xl sm:text-6xl"><span className="bg-[linear-gradient(transparent_55%,var(--color-marigold)_55%)] px-1">{t("staff.nav.questionnaires")}</span></h1></Reveal>
      <p className="mt-4 max-w-2xl text-lg text-navy/85">{t("staff.questionnairesSubtitle")}</p>
      {state.status === "loading" && <div className="mt-6"><LoadingState /></div>}
      {state.status === "error" && <div className="mt-6"><ErrorState message={state.message} onRetry={() => setVersion((v) => v + 1)} /></div>}
      {state.status === "ready" && (state.data.length === 0 ? <EmptyState title={t("staff.noQuestionnaires")} /> :
        state.data.map((q) => <Form key={q.id} q={q} onDone={() => setVersion((v) => v + 1)} />))}
    </div>
  );
}

function Form({ q, onDone }: { q: MyQuestionnaire; onDone: () => void }) {
  const { t } = useTranslation();
  const [vals, setVals] = useState<Record<string, Value>>({});
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const set = (id: string, v: Value) => setVals((p) => ({ ...p, [id]: v }));

  async function submit() {
    const answers = q.questions.filter((x) => vals[x.id]).map((x) => ({ question_id: x.id, value: vals[x.id].value, dont_know: !!vals[x.id].dont_know, prefer_not_to_answer: !!vals[x.id].prefer_not_to_answer }));
    if (answers.length === 0) { setMsg({ ok: false, text: t("staff.answerSomething") }); return; }
    setBusy(true); setMsg(null);
    try {
      const r = await staffApi.answer(q.id, `staff:${currentUserId() ?? ""}`, answers);
      setMsg({ ok: true, text: r.complete ? t("staff.answersSent") : t("staff.answersPartial") });
      if (r.complete) onDone();
    } catch (e) { setMsg({ ok: false, text: e instanceof HttpError || e instanceof Error ? e.message : t("common.errorGeneric") }); }
    finally { setBusy(false); }
  }
  return (
    <Reveal className="mt-10 max-w-3xl border-s-4 border-marigold ps-5">
      <h2 className="disp text-2xl"><bdi>{q.purpose}</bdi></h2>
      <p className="text-caption text-muted"><bdi>{q.case_id}</bdi></p>
      <div className="mt-4 space-y-5">{q.questions.map((qq) => <Field key={qq.id} q={qq} v={vals[qq.id]} onChange={(v) => set(qq.id, v)} />)}</div>
      <div role="status" aria-live="polite" className="mt-3">{msg && <Alert tone={msg.ok ? "info" : "warning"} compact>{msg.text}</Alert>}</div>
      <Button className="mt-4" disabled={busy} onClick={submit}>{t("staff.sendAnswers")}</Button>
    </Reveal>
  );
}

function Field({ q, v, onChange }: { q: Question; v?: Value; onChange: (v: Value) => void }) {
  const { t } = useTranslation();
  const special = (x: string): Value => (x === DK ? { value: "", dont_know: true } : x === PN ? { value: "", prefer_not_to_answer: true } : { value: x });
  const current = v?.dont_know ? DK : v?.prefer_not_to_answer ? PN : v?.value ?? "";
  const extras = <>{q.allow_dont_know && <option value={DK}>{t("staff.dontKnow")}</option>}{q.allow_prefer_not_to_answer && <option value={PN}>{t("staff.preferNot")}</option>}</>;
  if (q.answer_type === "free_text") {
    return <TextField label={q.text} value={v?.value ?? ""} onChange={(e) => onChange({ value: e.target.value })} hint={q.allow_prefer_not_to_answer ? undefined : undefined} />;
  }
  const options = q.answer_type === "yes_no" ? [t("staff.yes"), t("staff.no")] : q.answer_type === "scale" ? ["1", "2", "3", "4", "5"] : q.options;
  return (
    <SelectField label={q.text} value={current} onChange={(e) => onChange(special(e.target.value))}>
      <option value="">—</option>{options.map((o) => <option key={o} value={o}>{o}</option>)}{extras}
    </SelectField>
  );
}
