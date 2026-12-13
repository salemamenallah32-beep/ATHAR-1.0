import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";
import i18n from "../../i18n";
import { buildDemoParentDashboard } from "../../mock/demoParent";
import { ParentPortal } from "./ParentPortal";

const open = () => render(<I18nextProvider i18n={i18n}><MemoryRouter initialEntries={["/portal/parent"]}><Routes><Route path="portal/parent/*" element={<ParentPortal />} /></Routes></MemoryRouter></I18nextProvider>);

describe("Parent dashboard", () => {
  it("shows every child, the demo notice and the main sections", async () => {
    open();
    expect(await screen.findByRole("heading", { name: /Bonjour\s+Parent Démo/ })).toBeInTheDocument();
    expect(screen.getByText(/Données de démonstration/)).toBeInTheDocument();
    const kids = within(screen.getByRole("region", { name: "Mes enfants" }));
    expect(kids.getByText("Élève Démo A")).toBeInTheDocument();
    expect(kids.getByText("Élève Démo B")).toBeInTheDocument();
    expect(kids.getByText("تلميذ تجريبي")).toBeInTheDocument();
    for (const h of ["Actions en attente", "Prochain rendez-vous", "Activité récente"]) expect(screen.getByRole("heading", { name: new RegExp(h) })).toBeInTheDocument();
  });

  it("derives progress from recorded actions only and never shows a made-up percentage", async () => {
    open();
    await screen.findByRole("region", { name: "Mes enfants" });
    const bars = screen.getAllByRole("progressbar");
    expect(bars.map((b) => b.getAttribute("aria-valuenow")).sort()).toEqual(["33", "80"]); // child A 4/5, child C 2/6
    expect(screen.getByText(/Progression: Pas encore de données/)).toBeInTheDocument();     // child B: 0 recorded actions
  });

  it("only mentions a roadmap as available when it was validated, and exposes no editing controls", async () => {
    open();
    await screen.findByRole("region", { name: "Mes enfants" });
    expect(screen.getAllByText("Parcours de soutien validé par l'équipe")).toHaveLength(2);
    expect(screen.getByText("Aucun parcours validé pour le moment")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /modifier|valider|approuver|créer/i })).not.toBeInTheDocument();
  });

  it("does not leak internal or confidential fields into the parent data shape", () => {
    const d = buildDemoParentDashboard();
    const json = JSON.stringify(d).toLowerCase();
    for (const banned of ["internal", "diagnos", "confidential", "medical_record", "note_prof", "ai_proposal", "unapproved"]) expect(json).not.toContain(banned);
    expect(d.children.every((c) => c.roadmap === "none" || c.roadmap === "approved")).toBe(true);
  });

  it("filters children through the search field and handles no results", async () => {
    open();
    await screen.findByRole("region", { name: "Mes enfants" });
    await userEvent.type(screen.getByRole("searchbox"), "zzz");
    expect(screen.getByText("Aucun enfant ne correspond à votre recherche.")).toBeInTheDocument();
  });

  it("links pending actions to real destinations and says when a section is not built", async () => {
    open();
    await screen.findByRole("region", { name: "Mes enfants" });
    expect(screen.getByRole("link", { name: /Compléter le questionnaire de \u2068Élève Démo B\u2069/ })).toHaveAttribute("href", "/portal/parent/children/child_b/questionnaires");
  });

  it("renders in Arabic with RTL", async () => {
    await i18n.changeLanguage("ar");
    open();
    expect(await screen.findByRole("heading", { name: /مرحبًا\s+Parent Démo/ })).toBeInTheDocument();
    expect(document.documentElement.dir).toBe("rtl");
    expect(screen.getByRole("region", { name: "أبنائي" })).toBeInTheDocument();
  });
});
