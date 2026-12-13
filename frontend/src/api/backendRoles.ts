import type { components } from "./generated/athar";
import type { VerifiedRole } from "../session/authService";

/**
 * Backend (athar-backend, openapi.json snapshot) role -> frontend role.
 *
 * The two vocabularies do NOT line up. Rather than guess, every backend role is listed with how
 * sure the mapping is. "ambiguous"/"unmapped" roles must be settled with the backend team before the
 * matching portal is built; the HTTP auth service refuses to sign them in (see httpClient.ts).
 */
export type BackendRole = components["schemas"]["Role"];

export interface RoleMapping {
  frontend: VerifiedRole | null;
  confidence: "exact" | "ambiguous" | "unmapped";
  note: string;
}

export const BACKEND_ROLE_MAP: Record<BackendRole, RoleMapping> = {
  family: { frontend: "parent", confidence: "exact", note: "Backend 'family' is the parent/guardian account (one student_id per account today)." },
  teacher: { frontend: "teacher", confidence: "exact", note: "Same meaning." },
  support_staff: { frontend: "staff", confidence: "ambiguous", note: "Opens the staff portal. The frontend's finer categories (supervisor / social worker / medical / speech therapist) do not exist in the backend: needs a staff-category field." },
  follow_up_staff: { frontend: "staff", confidence: "ambiguous", note: "Opens the staff portal (own actions and questionnaires)." },
  case_manager: { frontend: "staff", confidence: "ambiguous", note: "Opens the staff portal with the case queue and the 4 human locks. Which professional category holds this role is undecided." },
  authorized_reviewer: { frontend: "staff", confidence: "ambiguous", note: "Opens the staff portal with the case queue and the 4 human locks." },
  leadership: { frontend: null, confidence: "unmapped", note: "Frontend has school_admin in contracts.ts but no leadership/dashboard portal yet." },
  admin: { frontend: "admin", confidence: "ambiguous", note: "Backend 'admin' manages accounts and resources and cannot read case content. Whether it is the school administrator or the platform super-admin is still undecided; the admin portal only uses endpoints this role is allowed to call." },
  student: { frontend: null, confidence: "unmapped", note: "No student portal in the frontend." },
  agent: { frontend: null, confidence: "unmapped", note: "Service account for AI agents: must never sign in through the UI." },
};

/** The frontend role for a backend role, or null when it is not (yet) safely mappable. */
export const toFrontendRole = (r: string): VerifiedRole | null =>
  (BACKEND_ROLE_MAP as Record<string, RoleMapping | undefined>)[r]?.frontend ?? null;
