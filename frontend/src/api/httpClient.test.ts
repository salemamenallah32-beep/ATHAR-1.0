import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { BACKEND_ROLE_MAP, toFrontendRole } from "./backendRoles";
import { http, httpAuthService, setToken } from "./httpClient";

const tok = (role: string) => ({ access_token: "T", token_type: "bearer", expires_in: 900, user_id: "u", role, display_name: "x", student_id: null, home: "/" });
const reply = (status: number, body: unknown) => Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

describe("backend role mapping", () => {
  it("maps only the unambiguous roles", () => {
    expect(toFrontendRole("family")).toBe("parent");
    expect(toFrontendRole("teacher")).toBe("teacher");
    expect(toFrontendRole("admin")).toBe("admin");
    for (const r of ["case_manager", "authorized_reviewer", "support_staff", "follow_up_staff"]) expect(toFrontendRole(r)).toBe("staff");   // staff portal; finer categories are not in the backend   // the admin portal only calls endpoints the backend admin role may call
    for (const r of ["student", "agent", "leadership", "unknown"]) expect(toFrontendRole(r)).toBeNull();
  });
  it("every backend role is documented", () => expect(Object.keys(BACKEND_ROLE_MAP).sort()).toEqual(
    ["admin", "agent", "authorized_reviewer", "case_manager", "family", "follow_up_staff", "leadership", "student", "support_staff", "teacher"]));
});

describe("http client", () => {
  const fetchMock = vi.fn();
  beforeEach(() => { vi.stubEnv("VITE_API_URL", "http://api.test/"); vi.stubGlobal("fetch", fetchMock); setToken(null); });
  afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); fetchMock.mockReset(); });

  it("logs a family account in as parent and then sends the bearer token", async () => {
    fetchMock.mockReturnValueOnce(reply(200, tok("family"))).mockReturnValueOnce(reply(200, { cases: [] }));
    await expect(httpAuthService.login("a@b.tn", "pw")).resolves.toEqual({ status: "ok", role: "parent" });
    expect(fetchMock.mock.calls[0][0]).toBe("http://api.test/auth/login");
    await http.getMyStudent();
    expect(fetchMock.mock.calls[1][1].headers.Authorization).toBe("Bearer T");
  });
  it("refuses roles without a safe mapping (agent, student) and keeps no token", async () => {
    fetchMock.mockReturnValueOnce(reply(200, tok("agent"))).mockReturnValueOnce(reply(401, { detail: "x" }));
    await expect(httpAuthService.login("a@b.tn", "pw")).resolves.toEqual({ status: "unavailable" });
    await expect(http.getMyStudent()).rejects.toMatchObject({ status: 401 });
    expect(fetchMock.mock.calls[1][1].headers.Authorization).toBeUndefined();
  });
  it("401 and 423 (locked) are 'invalid'; network errors are 'unavailable'", async () => {
    fetchMock.mockReturnValueOnce(reply(401, { detail: "bad" })).mockReturnValueOnce(reply(423, { detail: "locked" })).mockRejectedValueOnce(new TypeError("net"));
    await expect(httpAuthService.login("a", "b")).resolves.toEqual({ status: "invalid" });
    await expect(httpAuthService.login("a", "b")).resolves.toEqual({ status: "invalid" });
    await expect(httpAuthService.login("a", "b")).resolves.toEqual({ status: "unavailable" });
  });
  it("without VITE_API_URL nothing is sent", async () => {
    vi.stubEnv("VITE_API_URL", "");
    await expect(httpAuthService.login("a", "b")).resolves.toEqual({ status: "unavailable" });
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("expired session (401 with a token)", () => {
  it("clears the token and notifies listeners once", async () => {
    const { onUnauthorized } = await import("./httpClient");
    vi.stubEnv("VITE_API_URL", "http://api.test");
    const f = vi.fn().mockReturnValueOnce(reply(200, tok("family"))).mockReturnValueOnce(reply(401, { detail: "Jeton expiré" }));
    vi.stubGlobal("fetch", f);
    await httpAuthService.login("a", "b");
    const cb = vi.fn(); const off = onUnauthorized(cb);
    await expect(http.getMyStudent()).rejects.toMatchObject({ status: 401 });
    expect(cb).toHaveBeenCalledTimes(1);
    off(); vi.unstubAllEnvs(); vi.unstubAllGlobals();
  });
});

describe("admin session and calls", () => {
  const fetchMock = vi.fn();
  beforeEach(() => { vi.stubEnv("VITE_API_URL", "http://api.test"); vi.stubGlobal("fetch", fetchMock); setToken(null); });
  afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); fetchMock.mockReset(); setToken(null); });

  it("an admin login keeps the backend-verified role and user id in memory only", async () => {
    const { currentRole, currentUserId, hasToken } = await import("./httpClient");
    fetchMock.mockReturnValueOnce(reply(200, { ...tok("admin"), user_id: "ADMIN-01" }));
    await expect(httpAuthService.login("a@b.tn", "pw")).resolves.toEqual({ status: "ok", role: "admin" });
    expect([hasToken(), currentRole(), currentUserId()]).toEqual([true, "admin", "ADMIN-01"]);
    setToken(null);
    expect([hasToken(), currentRole(), currentUserId()]).toEqual([false, null, null]);
  });
  it("lists accounts and suspends one with the bearer token", async () => {
    setToken("T", "Admin", "admin", "ADMIN-01");
    fetchMock.mockReturnValueOnce(reply(200, [])).mockReturnValueOnce(reply(200, { id: "T-03", active: false }));
    await http.listUsers();
    await http.updateUser("T-03", { active: false });
    expect(fetchMock.mock.calls[0][0]).toBe("http://api.test/admin/users");
    expect(fetchMock.mock.calls[1][0]).toBe("http://api.test/admin/users/T-03");
    expect(fetchMock.mock.calls[1][1].method).toBe("PATCH");
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({ active: false });   // nothing else is sent
    expect(fetchMock.mock.calls[1][1].headers.Authorization).toBe("Bearer T");
  });
});
