/**
 * Minimal typed HTTP client for athar-backend (FastAPI). NOT wired in by default: `api` in client.ts is
 * still the mock. Enable by setting VITE_API_URL (e.g. http://localhost:8000) and using `httpAuthService`.
 *
 * Types come from ./generated/athar.d.ts, generated from the backend's contracts/openapi.json
 * (snapshot of backend commit ed6cabd). Regenerate with `npm run gen:api` after copying a newer openapi.json.
 *
 * Token handling: kept in MEMORY only (not localStorage), so a page reload signs the user out. The backend
 * has no refresh endpoint (human tokens last 15 min), so a 401 must send the user back to login.
 */
import type { components } from "./generated/athar";
import { toFrontendRole } from "./backendRoles";
import type { AuthService, LoginResult } from "../session/authService";

export type TokenOut = components["schemas"]["TokenOut"];
export type HumanLockDecision = components["schemas"]["LockDecisionIn"];
export type UserOut = components["schemas"]["UserOut"];
export type UserUpdate = components["schemas"]["UserUpdate"];
export type Resource = components["schemas"]["Resource"];

/** GET /dashboard/impact is untyped in openapi.json (plain dict). Shape read from app/routers/dashboard.py. */
export interface Impact {
  avg_days_signal_to_approved_plan: number | null;
  actions_total: number; actions_completed: number; actions_completed_rate: number | null;
  cases_closed: number; human_decisions: number;
}
/** GET /unmet-needs rows. */
export interface UnmetNeed { plan_id: number; action_id: number | null; need: string; reason: string; created_at: string }

/** GET /me/student is untyped in openapi.json (plain dict). Shape copied from contracts/examples/me_student_*.json. */
export interface MyStudent {
  student: { id: string; language: string; grade?: string; campus?: string; consents: Record<string, boolean> };
  cases: { id: string; status: string; opened: string }[];
  approved_plans: { case_id: string; objectives: string[]; approved_at: string;
    actions: { title: string; status: string; due_date: string | null }[] }[];
  questionnaires_to_answer: { id: number; case_id: string; language: string; purpose: string; questions: unknown[]; status: string }[];
}

export class HttpError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

const baseUrl = () => (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ?? "";
let token: string | null = null;
let displayName = "";
let role: string | null = null;
let userId: string | null = null;
let backendRole: string | null = null;
/** Session kept in MEMORY only. `role` is the FRONTEND role the backend-verified account maps to (never user-chosen). */
export const setToken = (t: string | null, name = "", r: string | null = null, uid: string | null = null, backend: string | null = null) => {
  token = t; displayName = t ? name : ""; role = t ? r : null; userId = t ? uid : null; backendRole = t ? backend : null;
};
/** Role name exactly as the backend returned it (e.g. case_manager). Used only to choose WHICH views to show; the backend authorises every call. */
export const currentBackendRole = () => backendRole;
/** Generic authenticated call for the staff portal (same token, same 401 handling). */
export const apiRequest = <T,>(path: string, init: RequestInit = {}) => request<T>(path, init);
export const currentDisplayName = () => displayName;
export const currentRole = () => role;
export const currentUserId = () => userId;
export const hasToken = () => token !== null;
/** Bearer token of the signed-in user, also accepted by the orchestrator service (same signing key). */
export const currentToken = () => token;

/** Called when an authenticated request gets 401 (token expired after 15 min; the backend has no refresh). The token is already cleared. */
const unauthorizedListeners = new Set<() => void>();
export function onUnauthorized(cb: () => void): () => void { unauthorizedListeners.add(cb); return () => { unauthorizedListeners.delete(cb); }; }

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const base = baseUrl();
  if (!base) throw new HttpError(0, "VITE_API_URL is not set");
  const headers: Record<string, string> = { "Content-Type": "application/json", ...(init.headers as Record<string, string>) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(base + path, { ...init, headers });
  if (!res.ok) {
    if (res.status === 401 && token) { setToken(null); unauthorizedListeners.forEach((cb) => cb()); }
    let detail = res.statusText;
    try { const j = await res.json(); if (typeof j.detail === "string") detail = j.detail; } catch { /* not JSON */ }
    throw new HttpError(res.status, detail);
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T);
}

export const http = {
  login: (email: string, password: string) =>
    request<TokenOut>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  getMyStudent: () => request<MyStudent>("/me/student"),
  // ---- administration (backend role `admin`)
  listUsers: () => request<UserOut[]>("/admin/users"),
  updateUser: (id: string, body: Partial<UserUpdate>) => request<UserOut>(`/admin/users/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify(body) }),
  listResources: () => request<Resource[]>("/resources?available_only=false"),
  impact: () => request<Impact>("/dashboard/impact"),
  unmetNeeds: () => request<UnmetNeed[]>("/unmet-needs"),
  /** Lock n in 1..4. reviewer identity comes from the token; never send it. */
  submitLock: (caseId: string, lock: 1 | 2 | 3 | 4, body: HumanLockDecision) =>
    request<unknown>(`/cases/${encodeURIComponent(caseId)}/locks/${lock}`, { method: "POST", body: JSON.stringify(body) }),
};

/**
 * AuthService backed by the real backend. The BACKEND decides the role; the UI never picks one.
 * Mapping rules: see backendRoles.ts. A valid login whose role has no safe frontend mapping is reported as
 * "unavailable" (and the token is dropped), because no portal exists for it yet.
 */
export const httpAuthService: AuthService = {
  async login(email, password): Promise<LoginResult> {
    try {
      const t = await http.login(email, password);
      const role = toFrontendRole(t.role);
      if (!role) { setToken(null); return { status: "unavailable" }; }
      setToken(t.access_token, t.display_name, role, t.user_id, t.role);
      return { status: "ok", role };
    } catch (e) {
      if (e instanceof HttpError && (e.status === 401 || e.status === 423)) return { status: "invalid" };
      return { status: "unavailable" };
    }
  },
};
