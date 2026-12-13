import type { CaseDetail, CaseStatus, Decision, MyAction, Priority } from "./staffApi";

/** Roles (as named by the backend) that review cases and take the 4 human decisions. */
export const REVIEWER_ROLES = ["case_manager", "authorized_reviewer"] as const;
export const isReviewer = (backendRole: string | null) => !!backendRole && (REVIEWER_ROLES as readonly string[]).includes(backendRole);

/** Decisions that must carry a written reason (same rule as the backend, services/locks.py::NEEDS_REASON). */
export const NEEDS_REASON: readonly Decision[] = ["reject", "modify", "close", "more_info", "adapt"];

export interface DecisionOption { id: Decision; needsReason: boolean; /** why it is unavailable, when it is */ blockedBy?: string[] }
export interface PendingLock { lock: 1 | 2 | 3 | 4; targetId: number | null; options: DecisionOption[] }

const opt = (id: Decision, blockedBy?: string[]): DecisionOption => ({ id, needsReason: NEEDS_REASON.includes(id), ...(blockedBy?.length ? { blockedBy } : {}) });

/**
 * Which human decision (lock) the case is waiting for, and which choices exist. Decided from the case status,
 * like the backend. The backend stays the authority: this only decides what to OFFER.
 * - Lock 3 "approve" is offered only for a plan the validator marked `validated` (all rules passed); otherwise it is
 *   listed as blocked with the failed rules. No justification can replace the validator.
 */
export function pendingLock(c: CaseDetail): PendingLock | null {
  switch (c.status as CaseStatus) {
    case "survey_pending_approval": {
      const draft = c.questionnaires.find((q) => q.status === "draft");
      return draft ? { lock: 1, targetId: draft.id, options: [opt("approve"), opt("reject")] } : null;
    }
    case "cause_analysis_pending":
      return { lock: 2, targetId: null, options: [opt("approve"), opt("more_info"), opt("reject")] };
    case "plan_pending_approval": {
      if (!c.plan) return null;
      const failed = (c.plan.validation_report.checks ?? []).filter((k) => !k.passed).map((k) => k.rule_id);
      const approvable = c.plan.status === "validated";
      return { lock: 3, targetId: c.plan.id, options: [approvable ? opt("approve") : opt("approve", failed.length ? failed : ["not_validated"]), opt("modify"), opt("reject")] };
    }
    case "follow_up_review": {
      const last = c.progress_reports[c.progress_reports.length - 1];
      return { lock: 4, targetId: last?.id ?? null, options: [opt("maintain"), opt("adapt"), opt("close")] };
    }
    default: return null;
  }
}

const RANK: Record<Priority, number> = { urgent: 0, high: 1, medium: 2, low: 3 };
export const byPriority = <T extends { priority: Priority }>(rows: T[]) => [...rows].sort((a, b) => RANK[a.priority] - RANK[b.priority]);

/** An action is late when its due date is before today and it is neither completed nor cancelled. */
export function isOverdue(a: Pick<MyAction, "due_date" | "status">, today: Date = new Date()): boolean {
  if (!a.due_date || a.status === "completed" || a.status === "cancelled") return false;
  const t = new Date(today.getFullYear(), today.getMonth(), today.getDate()).getTime();
  const [y, m, d] = a.due_date.split("-").map(Number);
  return new Date(y, m - 1, d).getTime() < t;
}
