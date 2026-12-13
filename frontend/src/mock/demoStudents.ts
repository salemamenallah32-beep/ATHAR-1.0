// SYNTHETIC DEMONSTRATION DATA. Invented names, not real students. Isolated from any production integration.
import type { StudentCardData } from "../ui/StudentCard";

export const demoStudents: StudentCardData[] = [
  { id: "demo_1", name: "Élève Démo A", school: "École démo", grade: "CM1", status: "stable",
    actionsCompleted: 4, actionsTotal: 5, updatedAt: "2026-12-10" },
  { id: "demo_2", name: "Élève Démo B", school: "École démo", grade: "CE2", status: "attention",
    actionsCompleted: 0, actionsTotal: 0, updatedAt: "2026-12-08" },
  { id: "demo_3", name: "تلميذ تجريبي", school: "مدرسة تجريبية", grade: "CM1", status: "in_support",
    actionsCompleted: 2, actionsTotal: 6, updatedAt: "2026-12-08" },
];
