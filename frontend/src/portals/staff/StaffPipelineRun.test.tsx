import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { CaseView } from "../../api/orchestratorApi";
import i18n from "../../i18n";

const orch = vi.hoisted(() => ({ get: vi.fn(), resume: vi.fn(), list: vi.fn(), agents: vi.fn(), start: vi.fn() }));
vi.mock("../../api/orchestratorApi", () => ({ orchestratorApi: orch, orchestratorEnabled: () => true }));
import { StaffPipelineRun } from "./StaffPipelineRun";

const ml = { p_abnormal: 0.93, data_source: "najda_dataset", student_id: "STU-00007", model_version: "najda-v2", note: "Not a diagnosis.",
  classes: [{ name: "social_access", label_fr: "situation sociale / accès à l'école", support_class: "attendance_access", category: "ATTENDANCE_ACCESS",
    probability: 0.97, flagged: true, top_factors: ["absence_rate_4w"] }] };
const view = (over: Partial<CaseView>): CaseView => ({
  case_id: "RUN-1", paused_at: "survey_lock", screen: "survey_review", allowed_actions: ["approve", "edit", "reject"], payload: {}, status: "surveys_drafted",
  fallbacks: [], ...over,
  state: { case_id: "RUN-1", situation_report: { signal_detected: true, categories: ["ATTENDANCE_ACCESS"], signals: [],
    indicators: { attendance_rate: 83, math_score: 17 }, ml }, surveys: [{ to: "family", questions: ["How does the student get to school?"] }],
    audit: [{ node: "agent1", actor: "system", ts: "2026-12-13T00:00:00Z" }], ...(over.state ?? {}) },
});

const open = () => render(<I18nextProvider i18n={i18n}><MemoryRouter initialEntries={["/ai/RUN-1"]}><Routes>
  <Route path="ai/:caseId" element={<StaffPipelineRun />} /></Routes></MemoryRouter></I18nextProvider>);

describe("AI workflow run", () => {
  beforeEach(() => { orch.get.mockReset().mockResolvedValue(view({})); orch.resume.mockReset(); });
  afterEach(() => vi.clearAllMocks());

  it("shows the ML signal and the surveys awaiting Lock 1, without the edit-only action", async () => {
    open();
    expect(await screen.findByRole("region", { name: "Verrou 1 · questionnaires" })).toBeInTheDocument();
    expect(screen.getByTestId("ml-card")).toHaveTextContent("97 %");
    expect(screen.getByText(/How does the student get to school/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Modifier" })).not.toBeInTheDocument();
  });

  it("requires a comment to reject, then sends the decision", async () => {
    orch.resume.mockResolvedValue(view({ screen: "closed", paused_at: null, allowed_actions: [] }));
    open();
    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "Rejeter" }));
    expect(screen.getByText(/commentaire est obligatoire/)).toBeInTheDocument();
    expect(orch.resume).not.toHaveBeenCalled();
    await user.type(screen.getByLabelText("Commentaire"), "questions trop longues");
    await user.click(screen.getByRole("button", { name: "Rejeter" }));
    expect(orch.resume).toHaveBeenCalledWith("RUN-1", { action: "reject", comment: "questions trop longues" });
    expect(await screen.findByText("Dossier clôturé.")).toBeInTheDocument();
  });
});
