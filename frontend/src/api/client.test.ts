import { describe, expect, it } from "vitest";
import { ApiError, mockApi } from "./client";

// Regression tests for the PRE-EXISTING demo API behaviour (must stay unchanged).
describe("existing mock API rules", () => {
  const base = { artifact_id: "a", artifact_version: 1 };
  it("rejects a decision a gate does not offer", async () => {
    await expect(mockApi.submitApproval("c", { ...base, gate: "lock_2_barrier_analysis", decision: "close" })).rejects.toBeInstanceOf(ApiError);
  });
  it("requires a reason to reject", async () => {
    await expect(mockApi.submitApproval("c", { ...base, gate: "lock_3_support_plan", decision: "reject" })).rejects.toThrow();
    await expect(mockApi.submitApproval("c", { ...base, gate: "lock_3_support_plan", decision: "reject", reason: "x" })).resolves.toBeUndefined();
  });
  it("requires a verification method for registrations", async () => {
    await expect(mockApi.decideRegistration("r", "verified", " ")).rejects.toThrow();
  });
});
