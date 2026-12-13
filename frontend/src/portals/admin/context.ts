import { createContext, useContext } from "react";
import type { AdminOverview } from "../../api/adminData";

export interface AdminData {
  data: AdminOverview;
  query: string;
  /** Suspends / reactivates an account on the backend, then refreshes the overview (no page flicker). */
  setUserActive: (id: string, active: boolean) => Promise<void>;
}
export const AdminDataContext = createContext<AdminData | null>(null);

export function useAdminData(): AdminData {
  const c = useContext(AdminDataContext);
  if (!c) throw new Error("useAdminData outside AdminPortal");
  return c;
}
