/**
 * Client for the ATHAR orchestrator service (LangGraph multi-agent workflow, port 8001 by default).
 * Enabled by VITE_ORCHESTRATOR_URL. The signed-in user's backend token is forwarded: the orchestrator checks
 * it with the same signing key and only accepts case managers, authorised reviewers and the agent account.
 * Shapes mirror orchestrator/api.py and orchestrator/schemas.py.
 */
import { currentToken, HttpError } from "./httpClient";

export type Screen = "survey_review" | "survey_responses" | "cause_validation" | "plan_approval" | "followup_data" | "followup_decision" | "closed";

export interface MlClass { name: string; label_fr: string; support_class: string; category: string; probability: number; flagged: boolean; top_factors: string[] }
export interface MlResult {
  id?: string | null; p_abnormal: number; abnormal: boolean; classes: MlClass[]; flagged_categories: string[]; priority: string;
  indicators: { attendance_rate: number; math_score: number }; model_version: string; note: string;
  features_used?: Record<string, number | null>; n_events?: number;
}
export interface Survey { to: "family" | "teacher" | "staff"; questions: string[] }
export interface Barrier { factor: string; source?: string; reason?: string; evidence?: string; status?: string }
export interface BarrierReport { confirmed: Barrier[]; hypotheses: Barrier[]; unknown: string[]; missing_info: string[]; confidence?: string; method?: string }
export interface PlanAction { id: string; what: string; owner?: string; due?: string; success_criteria?: string; priority?: string; expert_domain?: string }
export interface Plan { plan_id?: string; summary?: string; source?: string; objectives: string[]; actions: PlanAction[] }
export interface Match { resource_id: string; name: string; why?: string; access_conditions?: string; contact?: string; score?: number }
export interface ProgressReport { attendance_change: number; math_change: number; actions_done: string; proposal: string; summary: string; reasons?: string[]; alerts?: string[] }
export interface AuditEntry { node: string; actor: string; ts: string; [k: string]: unknown }
export interface OrchestratorState {
  case_id: string; student_id?: string; status?: string;
  situation_report?: { signal_detected: boolean; indicators?: { attendance_rate: number; math_score: number }; categories: string[];
    signals: { signal: string; source: string; evidence?: string }[]; priority?: string;
    ml?: { p_abnormal: number; classes: MlClass[]; data_source: string; student_id?: string; model_version: string; note: string } };
  surveys?: Survey[]; survey_responses?: Record<string, unknown>; barrier_report?: BarrierReport; plan?: Plan;
  matches?: Match[]; unmet_needs?: string[]; validation?: { passed: boolean; issues: string[] }; progress_report?: ProgressReport;
  audit?: AuditEntry[];
}
export interface CaseView {
  case_id: string; paused_at: string | null; screen: Screen; allowed_actions: string[];
  payload: Record<string, unknown> | null; status: string | null; fallbacks: { agent: string; errors: string[] }[]; state: OrchestratorState;
}
export interface RunRow { case_id: string; student_id: string | null; created_at: string | null; status: string | null; paused_at: string | null; screen: Screen; fallbacks: number }

export const orchestratorUrl = () => (import.meta.env.VITE_ORCHESTRATOR_URL as string | undefined)?.replace(/\/$/, "") ?? "";
export const orchestratorEnabled = () => orchestratorUrl() !== "";

async function call<T>(path: string, init: RequestInit = {}): Promise<T> {
  const base = orchestratorUrl();
  if (!base) throw new HttpError(0, "VITE_ORCHESTRATOR_URL is not set");
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const tok = currentToken();
  if (tok) headers.Authorization = `Bearer ${tok}`;
  const res = await fetch(base + path, { ...init, headers });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const j = await res.json();
      detail = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail);
    } catch { /* not JSON */ }
    throw new HttpError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const orchestratorApi = {
  agents: () => call<Record<string, "real" | "stub">>("/agents"),
  list: () => call<RunRow[]>("/cases"),
  get: (id: string) => call<CaseView>(`/cases/${encodeURIComponent(id)}`),
  start: (caseId: string, studentId?: string) =>
    call<CaseView>("/cases", { method: "POST", body: JSON.stringify({ case_id: caseId, ...(studentId ? { student_id: studentId } : {}) }) }),
  resume: (id: string, body: Record<string, unknown>) =>
    call<CaseView>(`/cases/${encodeURIComponent(id)}/resume`, { method: "POST", body: JSON.stringify(body) }),
};
