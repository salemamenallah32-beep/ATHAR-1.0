import { describe, expect, it } from "vitest";
import { parentDashboardFromBackend } from "./parentFromBackend";
import type { MyStudent } from "./httpClient";

const base: MyStudent = { student: { id: "STU-0002", language: "ar", grade: "L2", campus: "Tunis", consents: {} }, cases: [], approved_plans: [], questionnaires_to_answer: [] };
describe("parentDashboardFromBackend", () => {
  it("no plan -> no progress data (never 0%) and no roadmap", () => {
    const d = parentDashboardFromBackend("Fam", base);
    expect(d.children[0]).toMatchObject({ actionsTotal: 0, actionsCompleted: 0, roadmap: "none", status: "stable", name: "STU-0002" });
    expect(d.isDemo).toBe(false);
  });
  it("progress comes from recorded action statuses", () => {
    const d = parentDashboardFromBackend("Fam", { ...base, cases: [{ id: "C", status: "active", opened: "2026-01-01" }],
      approved_plans: [{ case_id: "C", objectives: [], approved_at: "2026-02-01", actions: [{ title: "a", status: "completed", due_date: null }, { title: "b", status: "in_progress", due_date: null }, { title: "c", status: "not_started", due_date: null }] }] });
    expect(d.children[0]).toMatchObject({ actionsCompleted: 1, actionsTotal: 3, roadmap: "approved", status: "in_support" });
  });
  it("a questionnaire to answer makes the parent the one we wait for", () => {
    const d = parentDashboardFromBackend("Fam", { ...base, questionnaires_to_answer: [{ id: 7, case_id: "C", language: "fr", purpose: "p", questions: [], status: "sent" }] });
    expect(d.children[0].status).toBe("waiting_parent");
    expect(d.pendingActions).toHaveLength(1);
  });
});
