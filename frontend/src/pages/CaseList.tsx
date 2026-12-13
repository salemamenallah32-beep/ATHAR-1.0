import { Link } from "react-router-dom";
import { api } from "../api/client";
import { AsyncView } from "../components/AsyncView";
import { Card } from "../components/EvidenceBadge";
import { useAsync } from "../useAsync";

const GATE_LABEL: Record<string, string> = {
  lock_1_questionnaire: "Questionnaire awaiting your approval",
  lock_2_barrier_analysis: "Analysis awaiting your validation",
  lock_3_support_plan: "Plan awaiting your approval",
  lock_4_followup: "Follow-up awaiting your decision",
};

export function CaseList() {
  const state = useAsync(() => api.listCases(), []);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">My cases</h1>
      <AsyncView state={state}>
        {(cases) => (
          <ul className="space-y-3">
            {cases.map((c) => (
              <li key={c.case_id}>
                <Card>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="font-semibold">{c.student_display_name}</h2>
                      <p className="text-sm text-muted">
                        Priority: {c.priority}
                        {c.sensitivity === "sensitive" && " · Sensitive case (never closed automatically)"}
                        {c.overdue_actions > 0 && ` · ${c.overdue_actions} overdue action`}
                      </p>
                    </div>
                    {c.pending_gate === "lock_2_barrier_analysis" ? (
                      <Link className="min-h-11 rounded-lg bg-navy px-4 py-2 text-sm font-semibold text-white"
                        to={`/pro/cases/${c.case_id}/barrier-review`}>
                        {GATE_LABEL[c.pending_gate]}
                      </Link>
                    ) : c.pending_gate ? (
                      <span className="text-sm text-muted">{GATE_LABEL[c.pending_gate]} (screen not built yet)</span>
                    ) : null}
                  </div>
                </Card>
              </li>
            ))}
          </ul>
        )}
      </AsyncView>
    </div>
  );
}
