import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { AdminOverview } from "../../api/adminData";
import { setToken } from "../../api/httpClient";
import i18n from "../../i18n";

const users = [
  { id: "ADMIN-01", email: "admin@x.tn", display_name: "Admin ATHAR", role: "admin", active: true, last_login_at: "2026-12-01T10:00:00Z", student_id: null },
  { id: "T-03", email: "t03@x.tn", display_name: "Enseignant T-03", role: "teacher", active: true, last_login_at: null, student_id: null },
  { id: "F-02", email: "f02@x.tn", display_name: "Famille 2", role: "family", active: false, last_login_at: null, student_id: "STU-0002" },
];
const overview = (): AdminOverview => ({
  users: users.map((x) => ({ ...x })) as AdminOverview["users"],
  resources: [{ id: 1, name: "Transport solidaire", type: "transport", description: "", city: "Tunis", eligibility: "x", contact: "", available: true, last_verified: "2026-06-01", is_sample: true },
              { id: 2, name: "Aide aux frais", type: "financial", description: "", city: "Tunis", eligibility: "x", contact: "", available: false, last_verified: "2026-06-01", is_sample: true }] as AdminOverview["resources"],
  impact: { avg_days_signal_to_approved_plan: null, actions_total: 0, actions_completed: 0, actions_completed_rate: null, cases_closed: 1, human_decisions: 4 },
  unmet: [],
});
const apiMock = vi.hoisted(() => ({ getAdminOverview: vi.fn(), setUserActive: vi.fn() }));
vi.mock("../../api/client", () => ({ api: apiMock, mockApi: apiMock, ApiError: class extends Error {} }));
import { AdminPortal } from "./AdminPortal";

const open = (path = "/portal/admin") => render(<I18nextProvider i18n={i18n}><MemoryRouter initialEntries={[path]}><Routes>
  <Route path="portal/admin/*" element={<AdminPortal />} /><Route path="login" element={<p>login page</p>} /></Routes></MemoryRouter></I18nextProvider>);

describe("Admin portal", () => {
  beforeEach(() => { apiMock.getAdminOverview.mockReset().mockImplementation(async () => overview()); apiMock.setUserActive.mockReset().mockResolvedValue({}); setToken("T", "Admin ATHAR", "admin", "ADMIN-01"); });
  afterEach(() => setToken(null));

  it("refuses anyone who is not a backend-verified admin", () => {
    setToken(null); open();
    expect(screen.getByText("login page")).toBeInTheDocument();
    expect(apiMock.getAdminOverview).not.toHaveBeenCalled();
  });

  it("shows real counts: 2 active, 1 suspended, 1 available resource, and flags sample resources", async () => {
    open();
    expect(await screen.findByRole("heading", { name: /Bonjour\s+Admin ATHAR/ })).toBeInTheDocument();
    const summary = within(screen.getByRole("region", { name: "Résumé" }));
    expect(summary.getByText("Comptes actifs").previousSibling).toHaveTextContent("2");
    expect(summary.getByText("Comptes suspendus").previousSibling).toHaveTextContent("1");
    expect(summary.getByText("Ressources disponibles").previousSibling).toHaveTextContent("1");
    expect(screen.getByText(/Ressources d'exemple/)).toBeInTheDocument();
    expect(screen.getAllByText("Pas encore de données").length).toBeGreaterThan(0);        // no recorded actions: never "0%"
  });

  it("states that admins only see aggregates, never case content", async () => {
    open();
    await screen.findByRole("heading", { name: /Bonjour/ });
    expect(screen.getByText(/aucun contenu de dossier/i)).toBeInTheDocument();
  });

  it("suspends an account only after confirmation, then reloads the real data", async () => {
    open("/portal/admin/accounts");
    const user = userEvent.setup();
    await screen.findByRole("heading", { name: "Comptes" });
    await user.click(screen.getByRole("button", { name: "Suspendre Enseignant T-03" }));
    expect(apiMock.setUserActive).not.toHaveBeenCalled();                                    // nothing yet: confirmation pending
    await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Suspendre" }));
    expect(apiMock.setUserActive).toHaveBeenCalledWith("T-03", false);
    expect(await screen.findByText("Compte mis à jour.")).toBeInTheDocument();
    expect(apiMock.getAdminOverview.mock.calls.length).toBeGreaterThanOrEqual(2);            // refreshed from the backend
  });

  it("cannot suspend your own account", async () => {
    open("/portal/admin/accounts");
    await screen.findByRole("heading", { name: "Comptes" });
    expect(screen.getByRole("button", { name: "Suspendre Admin ATHAR" })).toBeDisabled();
  });

  it("filters by role and offers reactivation for a suspended account", async () => {
    open("/portal/admin/accounts");
    const user = userEvent.setup();
    await screen.findByRole("heading", { name: "Comptes" });
    await user.selectOptions(screen.getByLabelText("Filtrer par rôle"), "family");
    expect(screen.queryByText("Enseignant T-03")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Réactiver Famille 2" })).toBeEnabled();
  });

  it("shows the backend error instead of inventing data", async () => {
    apiMock.getAdminOverview.mockReset().mockRejectedValue(new Error("Le portail d'administration a besoin du serveur ATHAR."));
    open();
    expect(await screen.findByText(/besoin du serveur ATHAR/)).toBeInTheDocument();
  });
});
