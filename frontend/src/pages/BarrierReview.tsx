/**
 * HUMAN LOCK 2 review screen: the exemplar for all four gates.
 * Principles: show sources and confidence, keep hypotheses visibly unconfirmed,
 * keep missing/contradictory information visible, make the decision explicit.
 */
import { useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api/client";
import { AsyncView } from "../components/AsyncView";
import { Button } from "../components/Button";
import { Card, EvidenceBadge } from "../components/EvidenceBadge";
import { SimulatedBanner } from "../components/SimulatedBanner";
import { SourceList } from "../components/SourceList";
import type { Decision } from "../types/contracts";
import { useAsync } from "../useAsync";

const OPTIONS: { value: Decision; label: string; help: string; needsNote: boolean }[] = [
  { value: "approve", label: "Validate this analysis", help: "The factors and their status are accurate.", needsNote: false },
  { value: "modify", label: "Correct it", help: "Change factors or status. A new version is kept; the original stays in history.", needsNote: true },
  { value: "request_more_investigation", label: "Ask for more investigation", help: "Information is missing or contradictory.", needsNote: true },
];

export function BarrierReview() {
  const { caseId = "" } = useParams();
  const state = useAsync(() => api.getBarrierReview(caseId), [caseId]);
  const [decision, setDecision] = useState<Decision | null>(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  const opt = OPTIONS.find((o) => o.value === decision);
  const canSubmit = !!decision && (!opt?.needsNote || note.trim().length > 0) && !busy;

  async function submit() {
    if (!decision) return;
    setBusy(true); setError(null);
    try {
      await api.submitApproval(caseId, {
        gate: "lock_2_barrier_analysis", artifact_id: `analysis_${caseId}`, artifact_version: 1,
        decision, reason: note.trim() || undefined,
      });
      setDone(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not record the decision.");
    } finally { setBusy(false); }
  }

  return (
    <div className="space-y-5">
      <header>
        <p className="text-sm font-semibold text-cerulean-ink">Human review 2 of 4 · Cause analysis</p>
        <h1 className="text-2xl font-bold">Review the analysis before support is planned</h1>
        <p className="mt-1 text-muted">
          The system suggests; you decide. Nothing moves forward until you record a decision.
        </p>
      </header>

      <AsyncView state={state}>
        {({ analysis, producedBy }) => (
          <>
            {producedBy.simulated && <SimulatedBanner />}

            <Card>
              <h2 className="text-lg font-semibold">Factors</h2>
              <ul className="mt-3 space-y-4">
                {analysis.factors.map((f) => (
                  <li key={f.id} className="border-t border-line pt-3 first:border-0 first:pt-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <EvidenceBadge kind={f.status === "confirmed" ? "confirmed" : "hypothesis"} />
                      {f.confidence !== null && (
                        <span className="text-xs text-muted">Confidence {Math.round(f.confidence * 100)}%</span>
                      )}
                    </div>
                    <p className="mt-1 font-medium">{f.description}</p>
                    <SourceList sources={f.sources} />
                  </li>
                ))}
              </ul>
            </Card>

            {analysis.contradictions.length > 0 && (
              <Card>
                <h2 className="flex items-center gap-2 text-lg font-semibold">Conflicting information <EvidenceBadge kind="conflict" /></h2>
                {analysis.contradictions.map((c) => (
                  <div key={c.topic} className="mt-3">
                    <p className="font-medium">{c.topic}</p>
                    <p className="text-sm text-muted">{c.description}</p>
                    <SourceList sources={c.sources} />
                  </div>
                ))}
              </Card>
            )}

            {analysis.missing_information.length > 0 && (
              <Card>
                <h2 className="flex items-center gap-2 text-lg font-semibold">Still unknown <EvidenceBadge kind="missing" /></h2>
                <ul className="mt-2 list-disc ps-5 text-sm text-muted">
                  {analysis.missing_information.map((m) => <li key={m}>{m}</li>)}
                </ul>
              </Card>
            )}

            <Card>
              <h2 className="text-lg font-semibold">Your decision</h2>
              {done ? (
                <p role="status" className="mt-2 rounded-lg border border-leaf bg-leaf/10 p-3 text-leaf-ink">
                  Decision recorded (demo: nothing was sent to a server).
                </p>
              ) : (
                <fieldset className="mt-3 space-y-3">
                  <legend className="sr-only">Choose a decision</legend>
                  {OPTIONS.map((o) => (
                    <label key={o.value} className="flex cursor-pointer gap-3 rounded-lg border border-line p-3 has-[:checked]:border-navy has-[:checked]:bg-canvas">
                      <input type="radio" name="decision" className="mt-1 size-5" checked={decision === o.value}
                        onChange={() => setDecision(o.value)} />
                      <span><span className="block font-semibold">{o.label}</span><span className="text-sm text-muted">{o.help}</span></span>
                    </label>
                  ))}
                  {opt?.needsNote && (
                    <div>
                      <label htmlFor="note" className="block text-sm font-semibold">Reason (required)</label>
                      <textarea id="note" rows={3} value={note} onChange={(e) => setNote(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-line p-2" />
                    </div>
                  )}
                  {error && <p role="alert" className="text-sm text-raspberry-ink">{error}</p>}
                  <Button onClick={submit} disabled={!canSubmit}>{busy ? "Recording…" : "Record decision"}</Button>
                </fieldset>
              )}
            </Card>
          </>
        )}
      </AsyncView>
    </div>
  );
}
