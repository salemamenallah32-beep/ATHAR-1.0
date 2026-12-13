import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { currentRole, hasToken } from "../api/httpClient";
import type { VerifiedRole } from "./authService";

/**
 * Route guard. The role comes from the BACKEND login (kept in memory); nothing here lets a user choose a role.
 * Hiding a screen never protects data (the backend authorises every call): this only avoids showing a portal
 * to someone who is not signed in as that role.
 */
export function RequireRole({ role, children }: { role: VerifiedRole | VerifiedRole[]; children: ReactNode }) {
  const allowed = Array.isArray(role) ? role : [role];
  const r = currentRole();
  return hasToken() && r !== null && (allowed as string[]).includes(r) ? <>{children}</> : <Navigate to="/login" replace />;
}
