import { describe, expect, it } from "vitest";
import { avatarForRole, summarizeUsers } from "./adminData";
import type { UserOut } from "./httpClient";

const u = (id: string, role: string, active = true, last: string | null = "2026-01-01T10:00:00Z"): UserOut =>
  ({ id, email: `${id}@x.tn`, display_name: id, role: role as UserOut["role"], active, last_login_at: last, student_id: null });

describe("summarizeUsers", () => {
  const users = [u("A1", "admin"), u("T1", "teacher"), u("T2", "teacher", false), u("F1", "family", true, null), u("F2", "family", false, null), u("X1", "mystery")];
  const s = summarizeUsers(users);
  it("counts total, active and suspended from the real list", () => expect([s.total, s.active, s.suspended]).toEqual([6, 4, 2]));
  it("groups by role in the display order, unknown roles last", () =>
    expect(s.byRole).toEqual([{ role: "admin", count: 1 }, { role: "teacher", count: 2 }, { role: "family", count: 2 }, { role: "mystery", count: 1 }]));
  it("lists suspended accounts, and 'never logged in' only for ACTIVE accounts", () => {
    expect(s.suspendedList.map((x) => x.id)).toEqual(["T2", "F2"]);
    expect(s.neverLoggedIn.map((x) => x.id)).toEqual(["F1"]);
  });
  it("is empty-safe", () => expect(summarizeUsers([])).toMatchObject({ total: 0, active: 0, suspended: 0, byRole: [] }));
  it("maps roles to the existing illustrations", () =>
    expect(["family", "student", "teacher", "admin", "case_manager"].map(avatarForRole)).toEqual(["parent", "student", "teacher", "staff", "staff"]));
});
