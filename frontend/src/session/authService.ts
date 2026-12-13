/**
 * Authentication boundary. NO real authentication exists yet and none is simulated here.
 * The login screen talks to this interface; today's implementation honestly reports "unavailable".
 * When the backend provides authentication, implement `AuthService` against it. The backend decides
 * the role; the UI never lets the user pick one and never trusts a client-side role.
 */
import { httpAuthService } from "../api/httpClient";

export type VerifiedRole = "parent" | "teacher" | "supervisor" | "medical" | "social_counselor" | "admin" | "staff";

export type LoginResult =
  | { status: "ok"; role: VerifiedRole }
  | { status: "invalid" }
  | { status: "unavailable" };

export interface AuthService {
  login(email: string, password: string): Promise<LoginResult>;
}

const unavailableService: AuthService = {
  async login() { return { status: "unavailable" }; },
};

/** Real backend login only when VITE_API_URL is set; otherwise the honest "unavailable" service. */
export const authService: AuthService = import.meta.env.VITE_API_URL ? httpAuthService : unavailableService;

/** Where to send a user after the BACKEND has verified their role. Admin has a separate, web-only entry point. */
export function routeForRole(role: VerifiedRole): string {
  if (role === "parent") return "/portal/parent";
  if (role === "admin") return "/portal/admin";
  return "/portal/staff"; // staff portal not built yet
}
