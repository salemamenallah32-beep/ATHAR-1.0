/**
 * Frontend API boundary.
 *
 * IMPORTANT: this is an INTERFACE the frontend needs, not a list of confirmed
 * backend endpoints. Only the mock implementation exists. When the backend
 * team confirms real endpoints, write `httpClient` against their OpenAPI spec.
 */
import type {
  ApprovalRequest, BarrierAnalysis, CaseSummary, HumanGate, ModelInfo, RegistrationRow,
  RegistrationStatus,
} from "../types/contracts";
import { agent2Info, barrierAnalysis, cases, registrations } from "../mock/data";
import { buildDemoParentDashboard } from "../mock/demoParent";
import type { ParentDashboard } from "../types/parent";
import { currentDisplayName, http, type UserOut } from "./httpClient";
import type { AdminOverview } from "./adminData";
import { parentDashboardFromBackend } from "./parentFromBackend";

export interface BarrierReview { analysis: BarrierAnalysis; producedBy: ModelInfo }

export interface AtharApi {
  listCases(): Promise<CaseSummary[]>;
  getBarrierReview(caseId: string): Promise<BarrierReview>;
  submitApproval(caseId: string, req: ApprovalRequest): Promise<void>;
  listRegistrations(): Promise<RegistrationRow[]>;
  decideRegistration(id: string, decision: RegistrationStatus, method: string): Promise<void>;
  /** Parent portal home data. MOCK ONLY for now: not a confirmed backend endpoint. */
  getParentDashboard(): Promise<ParentDashboard>;
  /** Administration: REAL backend only. There is deliberately no mock for admin data. */
  getAdminOverview(): Promise<AdminOverview>;
  setUserActive(id: string, active: boolean): Promise<UserOut>;
}

/** Mirrors the contract rules so the UI can fail fast; the backend remains the authority. */
const ALLOWED: Record<HumanGate, string[]> = {
  lock_1_questionnaire: ["approve", "modify", "reject"],
  lock_2_barrier_analysis: ["approve", "modify", "request_more_investigation"],
  lock_3_support_plan: ["approve", "modify", "reject"],
  lock_4_followup: ["maintain", "adapt", "close"],
};

export class ApiError extends Error {}

const wait = (ms = 250) => new Promise((r) => setTimeout(r, ms));

export const mockApi: AtharApi = {
  async listCases() { await wait(); return cases; },
  async getBarrierReview() { await wait(); return { analysis: barrierAnalysis, producedBy: agent2Info }; },
  async submitApproval(_caseId, req) {
    await wait();
    if (!ALLOWED[req.gate].includes(req.decision)) throw new ApiError("Decision not valid at this gate.");
    if (req.decision === "reject" && !req.reason?.trim()) throw new ApiError("A rejection reason is required.");
  },
  async listRegistrations() { await wait(); return registrations; },
  async decideRegistration(_id, _decision, method) {
    await wait();
    if (!method.trim()) throw new ApiError("Say how the parent–child link was verified.");
  },
  async getParentDashboard() { await wait(); return buildDemoParentDashboard(); },
  async getAdminOverview() { throw new ApiError("The admin portal needs the backend (set VITE_API_URL)."); },
  async setUserActive() { throw new ApiError("The admin portal needs the backend (set VITE_API_URL)."); },
};

/** Real parent dashboard when VITE_API_URL is set; every other screen is still MOCK (no confirmed endpoint yet). */
const httpApi: AtharApi = {
  ...mockApi,
  async getParentDashboard() { return parentDashboardFromBackend(currentDisplayName(), await http.getMyStudent()); },
  async getAdminOverview() {
    const [users, resources, impact, unmet] = await Promise.all([http.listUsers(), http.listResources(), http.impact(), http.unmetNeeds()]);
    return { users, resources, impact, unmet };
  },
  setUserActive: (id, active) => http.updateUser(id, { active }),
};
export const api: AtharApi = import.meta.env.VITE_API_URL ? httpApi : mockApi;
