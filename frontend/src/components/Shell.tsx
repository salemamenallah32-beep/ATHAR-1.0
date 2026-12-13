import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { usePersona, type Persona } from "../auth";
import { Wordmark } from "./Wordmark";

const NAV: Record<Persona, { to: string; label: string }[]> = {
  parent: [{ to: "/parent", label: "My child" }],
  professional: [{ to: "/pro/cases", label: "My cases" }],
  admin: [{ to: "/admin/registrations", label: "Registrations" }],
};
const HOME: Record<Persona, string> = { parent: "/parent", professional: "/pro/cases", admin: "/admin/registrations" };

export function Shell() {
  const { persona, setPersona } = usePersona();
  const nav = useNavigate();
  return (
    <div className="min-h-screen">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:m-2 focus:rounded focus:bg-white focus:p-2">
        Skip to content
      </a>
      <header className="border-b border-line bg-surface">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <Wordmark />
          <label className="flex items-center gap-2 text-sm text-muted">
            Demo view
            <select
              className="min-h-11 rounded-lg border border-line bg-surface px-2 text-navy"
              value={persona}
              onChange={(e) => { const p = e.target.value as Persona; setPersona(p); nav(HOME[p]); }}
            >
              <option value="parent">Parent / guardian</option>
              <option value="professional">Professional</option>
              <option value="admin">School administration</option>
            </select>
          </label>
        </div>
        <nav aria-label="Main" className="mx-auto flex max-w-5xl gap-4 px-4">
          {NAV[persona].map((n) => (
            <NavLink key={n.to} to={n.to}
              className={({ isActive }) => `border-b-4 py-2 text-sm font-semibold ${isActive ? "border-cerulean text-navy" : "border-transparent text-muted"}`}>
              {n.label}
            </NavLink>
          ))}
        </nav>
      </header>
      <main id="main" className="mx-auto max-w-5xl px-4 py-6"><Outlet /></main>
    </div>
  );
}
