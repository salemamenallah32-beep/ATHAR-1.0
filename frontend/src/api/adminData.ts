import type { Impact, Resource, UnmetNeed, UserOut } from "./httpClient";

/** Everything the admin dashboard shows, loaded from the REAL backend (no mock). */
export interface AdminOverview { users: UserOut[]; resources: Resource[]; impact: Impact; unmet: UnmetNeed[] }

/** Display order of roles in the "accounts by role" list. */
export const ROLE_ORDER = ["admin", "leadership", "case_manager", "authorized_reviewer", "teacher", "support_staff", "follow_up_staff", "family", "student", "agent"] as const;

export interface UserSummary {
  total: number; active: number; suspended: number;
  byRole: { role: string; count: number }[];
  suspendedList: UserOut[]; neverLoggedIn: UserOut[];
}

export function summarizeUsers(users: UserOut[]): UserSummary {
  const counts = new Map<string, number>();
  for (const u of users) counts.set(u.role, (counts.get(u.role) ?? 0) + 1);
  const known = ROLE_ORDER.filter((r) => counts.has(r)).map((r) => ({ role: r as string, count: counts.get(r)! }));
  const other = [...counts.keys()].filter((r) => !(ROLE_ORDER as readonly string[]).includes(r)).sort().map((r) => ({ role: r, count: counts.get(r)! }));
  const active = users.filter((u) => u.active).length;
  return {
    total: users.length, active, suspended: users.length - active,
    byRole: [...known, ...other],
    suspendedList: users.filter((u) => !u.active),
    // Only ACTIVE accounts that never signed in matter (a suspended one is already in the other list).
    neverLoggedIn: users.filter((u) => u.active && !u.last_login_at),
  };
}

/** Avatar illustration for an account role (illustrations depend on the role, not on the person). */
export function avatarForRole(role: string): "student" | "parent" | "teacher" | "staff" {
  return role === "family" ? "parent" : role === "student" ? "student" : role === "teacher" ? "teacher" : "staff";
}
