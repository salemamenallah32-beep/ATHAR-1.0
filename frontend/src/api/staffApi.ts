/**
 * Staff-portal calls to athar-backend. REAL backend only (no mock): without VITE_API_URL every call fails and the
 * page shows the error. Response shapes are hand-typed from the backend routers/examples (they are untyped in
 * openapi.json): app/routers/me.py, cases.py::case_detail, dashboard.py, workflow.py.
 */
import { apiRequest } from "./httpClient";

export type CaseStatus = "new_case" | "routine_monitoring" | "needs_investigation" | "survey_pending_approval" | "surveys_sent"
  | "incomplete_responses" | "responses_complete" | "cause_analysis_pending" | "planning" | "plan_pending_approval" | "active"
  | "follow_up_review" | "closed";
export type Priority = "low" | "medium" | "high" | "urgent";
export type ActionStatus = "not_started" | "in_progress" | "completed" | "delayed" | "not_available" | "cancelled";
export type Decision = "approve" | "modify" | "reject" | "more_info" | "maintain" | "adapt" | "close";

export interface CaseRow {
  id: string; student_id: string; status: CaseStatus; priority: Priority; support_classes: string[];
  summary: string; opening_reason: string; owner: string | null; created_at: string; updated_at: string;
}
export interface Signal { id: number; indicator: string; description: string; value_before: number | null; value_after: number | null; support_class: string | null }
export interface Question { id: string; text: string; answer_type: "single_choice" | "multi_choice" | "scale" | "free_text" | "yes_no"; options: string[]; allow_dont_know: boolean; allow_prefer_not_to_answer: boolean }
export interface AnswerRow { question_id: string; value: unknown; dont_know?: boolean; prefer_not_to_answer?: boolean }
export interface QuestionnaireRow { id: number; case_id: string; respondent_type: string; purpose: string; status: string; questions: Question[]; answers: AnswerRow[]; language: string }
export interface Factor { id: number; support_class: string; description: string; status: "confirmed" | "hypothesis" | "unknown"; confidence: string; validated: boolean }
export interface PlanAction { id: number; title: string; owner_name: string | null; due_date: string | null; indicator: string | null; target: string | null; status: ActionStatus }
export interface ValidationCheck { rule_id: string; passed: boolean; message: string }
export interface PlanBundle { id: number; version: number; status: string; objectives: string[]; correction_loops: number;
  validation_report: { verdict?: string; checks?: ValidationCheck[]; next?: string }; actions: PlanAction[]; matches: { id: number; unmet_need: string | null; resource_id: number | null }[] }
export interface ProgressReportRow { id: number; evolution: string; proposal: string; actions_completed: number; actions_total: number; summary: string; created_at: string }
export interface ValidationRow { id: number; lock: number; decision: string; reviewer_id: string; reviewer_role: string; reason: string; created_at: string }
export interface CaseDetail extends CaseRow {
  student: { id: string; grade: string; campus: string } | null;
  classification: { support_class: string; confidence: number; justification: string }[];
  missing_information: string[];
  signals: Signal[]; questionnaires: QuestionnaireRow[]; factors: Factor[];
  plan: PlanBundle | null; progress_reports: ProgressReportRow[]; validations: ValidationRow[];
}
export interface MyAction { id: number; case_id: string; title: string; description: string; owner_name: string | null; due_date: string | null; indicator: string | null; target: string | null; status: ActionStatus }
export interface MyQuestionnaire { id: number; case_id: string; language: string; purpose: string; questions: Question[]; status: string }
export interface Summary { total_cases: number; pending_locks: { case_id: string; lock: number; priority: Priority }[]; by_status: Record<string, number> }
export interface Alerts { urgent_cases: string[]; overdue_actions: { case_id: string; action_id: number; title: string; owner: string | null; due_date: string }[] }
export interface LockResult { case_id: string; lock: number; decision: string; new_status: string; message: string }

export const staffApi = {
  myCases: () => apiRequest<CaseRow[]>("/me/cases"),
  caseDetail: (id: string) => apiRequest<CaseDetail>(`/cases/${encodeURIComponent(id)}`),
  summary: () => apiRequest<Summary>("/dashboard/summary"),
  alerts: () => apiRequest<Alerts>("/dashboard/alerts"),
  /** The reviewer identity comes from the token; the body never carries it. */
  decide: (caseId: string, lock: 1 | 2 | 3 | 4, body: { decision: Decision; target_id?: number | null; reason?: string }) =>
    apiRequest<LockResult>(`/cases/${encodeURIComponent(caseId)}/locks/${lock}`, { method: "POST", body: JSON.stringify(body) }),
  myActions: () => apiRequest<MyAction[]>("/me/actions"),
  updateAction: (id: number, status: ActionStatus) => apiRequest<MyAction>(`/actions/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }),
  myQuestionnaires: () => apiRequest<MyQuestionnaire[]>("/me/questionnaires"),
  answer: (id: number, respondentLabel: string, answers: { question_id: string; value?: string | null; dont_know?: boolean; prefer_not_to_answer?: boolean }[]) =>
    apiRequest<{ status: string; complete: boolean; missing: string[] }>(`/questionnaires/${id}/answers`, { method: "POST", body: JSON.stringify({ respondent_label: respondentLabel, answers }) }),
};
