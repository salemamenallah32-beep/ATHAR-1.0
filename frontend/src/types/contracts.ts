/**
 * HAND-WRITTEN SUBSET of ../../contracts (DRAFT v0.1). Not authoritative.
 * Replace with types generated from contracts/schemas/*.json once the team
 * agrees on the contracts. Field names mirror the Pydantic models.
 */
export type Role =
  | "parent" | "teacher" | "supervisor" | "social_counselor"
  | "medical_professional" | "support_staff" | "school_admin";

export type SupportCategory =
  | "learning" | "attendance_access" | "social_wellbeing" | "accessibility";

export type FactorStatus = "confirmed" | "hypothesis";
export type SourceKind =
  | "school_indicator" | "teacher_observation" | "parent_report" | "survey_response"
  | "support_staff_report" | "authorized_assessment" | "system_rule";

export interface SourceRef {
  kind: SourceKind;
  ref_id: string;
  description: string;
  authorized: boolean;
}

export interface ModelInfo {
  agent: string;
  model: string | null;
  version: string;
  /** When true the UI MUST show that the output is simulated. */
  simulated: boolean;
}

export interface BarrierFactor {
  id: string;
  category: SupportCategory;
  description: string;
  status: FactorStatus;
  sources: SourceRef[];
  confidence: number | null;
}

export interface Contradiction {
  topic: string;
  sources: SourceRef[];
  description: string;
}

export interface BarrierAnalysis {
  case_id: string;
  factors: BarrierFactor[];
  contradictions: Contradiction[];
  missing_information: string[];
  clarification_questions: string[];
}

export type HumanGate =
  | "lock_1_questionnaire" | "lock_2_barrier_analysis"
  | "lock_3_support_plan" | "lock_4_followup";

export type Decision =
  | "approve" | "modify" | "reject" | "request_more_investigation"
  | "maintain" | "adapt" | "close";

export interface ApprovalRequest {
  gate: HumanGate;
  artifact_id: string;
  artifact_version: number;
  decision: Decision;
  reason?: string;
}

export type RegistrationStatus = "pending" | "verified" | "rejected" | "needs_info";

export interface CaseSummary {
  case_id: string;
  student_display_name: string;
  status: string;
  priority: "routine" | "attention" | "urgent";
  sensitivity: "standard" | "sensitive";
  pending_gate: HumanGate | null;
  overdue_actions: number;
}

export interface RegistrationRow {
  id: string;
  child_display_name: string;
  guardian_display_name: string;
  relationship: string;
  status: RegistrationStatus;
  submitted_at: string;
}
