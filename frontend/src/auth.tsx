/**
 * DEMO ONLY role switcher so the three interfaces can be reviewed.
 * This is NOT authentication. Real authentication and every permission check
 * belong to the backend; hiding screens here never protects data.
 */
import { createContext, useContext, useState, type ReactNode } from "react";

export type Persona = "parent" | "professional" | "admin";
const Ctx = createContext<{ persona: Persona; setPersona: (p: Persona) => void } | null>(null);

export function PersonaProvider({ children }: { children: ReactNode }) {
  const [persona, setPersona] = useState<Persona>("professional");
  return <Ctx.Provider value={{ persona, setPersona }}>{children}</Ctx.Provider>;
}

export function usePersona() {
  const c = useContext(Ctx);
  if (!c) throw new Error("usePersona outside PersonaProvider");
  return c;
}
