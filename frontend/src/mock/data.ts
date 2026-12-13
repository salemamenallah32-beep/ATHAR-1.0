// SYNTHETIC DATA ONLY. No real students. Names are invented.
import type { BarrierAnalysis, CaseSummary, ModelInfo, RegistrationRow } from "../types/contracts";

export const agent2Info: ModelInfo = {
  agent: "agent2", model: null, version: "mock-0.1", simulated: true,
};

export const cases: CaseSummary[] = [
  { case_id: "case_demo0001", student_display_name: "Student A (demo)", status: "investigating",
    priority: "attention", sensitivity: "standard", pending_gate: "lock_2_barrier_analysis",
    overdue_actions: 0 },
  { case_id: "case_demo0002", student_display_name: "Student B (demo)", status: "under_follow_up",
    priority: "routine", sensitivity: "sensitive", pending_gate: "lock_4_followup",
    overdue_actions: 1 },
];

export const registrations: RegistrationRow[] = [
  { id: "reg_1", child_display_name: "Child C (demo)", guardian_display_name: "Guardian C (demo)",
    relationship: "mother", status: "pending", submitted_at: "2026-12-10T09:30:00Z" },
  { id: "reg_2", child_display_name: "Child D (demo)", guardian_display_name: "Guardian D (demo)",
    relationship: "legal guardian", status: "needs_info", submitted_at: "2026-12-09T14:05:00Z" },
];

export const barrierAnalysis: BarrierAnalysis = {
  case_id: "case_demo0001",
  factors: [
    { id: "f1", category: "attendance_access", status: "confirmed", confidence: 0.82,
      description: "Frequent late arrivals on Monday mornings.",
      sources: [
        { kind: "school_indicator", ref_id: "ind_12", description: "Attendance log, term 1", authorized: false },
        { kind: "parent_report", ref_id: "ans_3", description: "Family questionnaire, Q3", authorized: false },
      ] },
    { id: "f2", category: "learning", status: "hypothesis", confidence: 0.45,
      description: "Difficulty keeping up with written work in the second half of term.",
      sources: [
        { kind: "teacher_observation", ref_id: "obs_7", description: "Teacher note, 4 Nov", authorized: false },
      ] },
  ],
  contradictions: [
    { topic: "Homework routine at home",
      description: "Family reports a regular routine; the teacher reports unfinished homework most weeks.",
      sources: [
        { kind: "parent_report", ref_id: "ans_5", description: "Family questionnaire, Q5", authorized: false },
        { kind: "teacher_observation", ref_id: "obs_9", description: "Teacher note, 18 Nov", authorized: false },
      ] },
  ],
  missing_information: ["No information yet on transport to school.", "No teacher answer on reading aloud."],
  clarification_questions: ["Ask the family how the child travels to school on Mondays."],
};
