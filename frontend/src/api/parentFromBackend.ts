import type { MyStudent } from "./httpClient";
import type { ParentChild, ParentDashboard } from "../types/parent";
import type { SituationStatus } from "../ui/StatusBadge";

/**
 * Builds the parent dashboard from what athar-backend really returns (GET /me/student).
 * The backend has NO endpoint for notifications, appointments or activity, and gives no child name
 * (pseudonymised id only), so those parts are empty / the id is shown. Gaps are reported to the backend team.
 */
export function parentDashboardFromBackend(guardianName: string, s: MyStudent): ParentDashboard {
  const actions = s.approved_plans.flatMap((p) => p.actions);
  const completed = actions.filter((a) => a.status === "completed").length;
  const statuses = s.cases.map((c) => c.status);
  const status: SituationStatus =
    s.questionnaires_to_answer.length > 0 ? "waiting_parent"
    : statuses.some((x) => x === "active" || x === "follow_up_review") ? "in_support"
    : statuses.length === 0 || statuses.every((x) => x === "closed" || x === "routine_monitoring") ? "stable"
    : "attention";
  const dates = [...s.approved_plans.map((p) => p.approved_at), ...s.cases.map((c) => c.opened)].sort();
  const child: ParentChild = {
    id: s.student.id,
    name: s.student.id, // pseudonym: the backend does not expose the child's name to the family
    school: s.student.campus ?? "",
    grade: s.student.grade ?? "",
    status,
    actionsCompleted: completed,
    actionsTotal: actions.length, // 0 when there is no approved plan -> UI shows "no data"
    updatedAt: dates.length ? dates[dates.length - 1] : new Date().toISOString(),
    roadmap: s.approved_plans.length > 0 ? "approved" : "none",
  };
  const now = new Date().toISOString();
  return {
    guardianName,
    isDemo: false,
    children: [child],
    // The backend has no due date on questionnaires: "today" is a placeholder, not data.
    pendingActions: s.questionnaires_to_answer.map((q) => ({ id: `q${q.id}`, kind: "questionnaire" as const, childId: child.id, childName: child.name, due: now })),
    notifications: [], activity: [], appointments: [],
  };
}
