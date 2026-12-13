import { createContext, useContext } from "react";
import type { ParentDashboard } from "../../types/parent";

export interface ParentData { data: ParentDashboard; query: string }
export const ParentDataContext = createContext<ParentData | null>(null);

export function useParentData(): ParentData {
  const c = useContext(ParentDataContext);
  if (!c) throw new Error("useParentData outside ParentPortal");
  return c;
}
