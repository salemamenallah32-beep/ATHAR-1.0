// SYNTHETIC DEMONSTRATION DATA. Invented people and schools; no real students. Dates are relative to "now"
// so the demo never looks stale. Isolated from production integration (only imported by the mock API).
import type { ParentDashboard } from "../types/parent";

const day = (offset: number, hour = 9) => {
  const d = new Date(); d.setDate(d.getDate() + offset); d.setHours(hour, 0, 0, 0); return d.toISOString();
};

export function buildDemoParentDashboard(): ParentDashboard {
  return {
    guardianName: "Parent Démo",
    isDemo: true,
    children: [
      { id: "child_a", name: "Élève Démo A", school: "École démo", grade: "CM1", status: "stable",
        actionsCompleted: 4, actionsTotal: 5, updatedAt: day(-2), roadmap: "approved" },
      { id: "child_b", name: "Élève Démo B", school: "École démo", grade: "CE2", status: "attention",
        actionsCompleted: 0, actionsTotal: 0, updatedAt: day(-4), roadmap: "none" },
      { id: "child_c", name: "تلميذ تجريبي", school: "École démo", grade: "CM1", status: "in_support",
        actionsCompleted: 2, actionsTotal: 6, updatedAt: day(-4), roadmap: "approved" },
    ],
    pendingActions: [
      { id: "p1", kind: "questionnaire", childId: "child_b", childName: "Élève Démo B", due: day(0) },
      { id: "p2", kind: "appointment_reminder", childId: "child_c", childName: "تلميذ تجريبي", due: day(1) },
    ],
    notifications: [
      { id: "n1", kind: "report_available", childName: "Élève Démo A", at: day(-1), unread: true },
      { id: "n2", kind: "roadmap_updated", childName: "تلميذ تجريبي", at: day(-2), unread: true },
      { id: "n3", kind: "team_message", childName: "Élève Démo B", at: day(-3), unread: true },
    ],
    activity: [
      { id: "a1", kind: "action_completed", childName: "Élève Démo A", at: day(-1, 14) },
      { id: "a2", kind: "report_shared", childName: "Élève Démo A", at: day(-2, 10) },
      { id: "a3", kind: "appointment_confirmed", childName: "تلميذ تجريبي", at: day(-3, 16) },
    ],
    appointments: [
      { id: "ap1", childName: "تلميذ تجريبي", at: day(1, 14), location: "Bureau 2, École démo",
        professionalName: "Prof. Démo", professionalCategory: "social_counselor", status: "confirmed" },
    ],
  };
}
