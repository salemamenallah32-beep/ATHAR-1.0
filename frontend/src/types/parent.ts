/**
 * Parent-facing VIEW MODELS owned by the frontend. These describe what the Parent portal needs;
 * they are NOT confirmed backend contracts. When the backend defines real responses, map them to
 * these shapes inside the API client.
 *
 * Privacy rule baked into the shape: a parent never receives internal professional notes,
 * restricted medical/social records, or the CONTENT of an unapproved roadmap. Only whether a
 * validated roadmap exists.
 */
import type { SituationStatus } from "../ui/StatusBadge";

export type StaffCategory = "teacher" | "supervisor" | "medical" | "social_counselor";

export interface ParentChild {
  id: string;
  name: string;
  school: string;
  grade: string;
  status: SituationStatus;
  /** Progress = completedActions / totalActions, from RECORDED intervention actions only. */
  actionsCompleted: number;
  actionsTotal: number;
  updatedAt: string;
  /** "approved" only after professional validation. Parents cannot create, edit or approve. */
  roadmap: "none" | "approved";
}

export type PendingKind = "questionnaire" | "information_request" | "appointment_reminder";
export interface PendingAction { id: string; kind: PendingKind; childId: string; childName: string; due: string }

export type NotificationKind = "report_available" | "roadmap_updated" | "team_message";
export interface ParentNotification { id: string; kind: NotificationKind; childName: string; at: string; unread: boolean }

export type ActivityKind = "action_completed" | "report_shared" | "appointment_confirmed";
export interface ActivityItem { id: string; kind: ActivityKind; childName: string; at: string }

export interface Appointment {
  id: string; childName: string; at: string; location: string;
  professionalName: string; professionalCategory: StaffCategory; status: "confirmed" | "requested";
}

export interface ParentDashboard {
  guardianName: string;
  children: ParentChild[];
  pendingActions: PendingAction[];
  notifications: ParentNotification[];
  activity: ActivityItem[];
  appointments: Appointment[];
  /** True while data comes from the mock layer. The UI must show the demo notice. */
  isDemo: boolean;
}
