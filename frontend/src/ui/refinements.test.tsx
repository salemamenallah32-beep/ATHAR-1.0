import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import i18n, { formatDate, formatTime } from "../i18n";
import { ParentPortal } from "../portals/parent/ParentPortal";
import { Alert } from "./States";
import { SearchBar } from "./TopBar";

const AT = new Date(2026, 11, 13, 14, 0); // 13 Dec 2026, 14:00 local

describe("date and time formatting is locale-aware, 24-hour, and separated", () => {
  it("French shows 14:00, never PM", () => {
    expect(formatTime(AT)).toBe("14:00");
    expect(formatDate(AT, { dateStyle: "medium", timeStyle: "short" })).not.toMatch(/PM|AM/i);
    expect(formatDate(AT)).toMatch(/13/);
  });
  it("Arabic uses Latin digits and 24-hour time with no am/pm marker", async () => {
    await i18n.changeLanguage("ar");
    expect(formatTime(AT)).toBe("14:00");
    expect(formatTime(AT)).not.toMatch(/[صم]/);
    expect(formatDate(AT)).toMatch(/13/);
  });
});

describe("bidi isolation of interpolated names", () => {
  it("wraps inserted names in FSI/PDI in both languages so Latin names cannot reorder Arabic sentences", async () => {
    expect(i18n.t("pendingKind.questionnaire", { child: "Élève Démo B" })).toBe("Compléter le questionnaire de ⁨Élève Démo B⁩");
    await i18n.changeLanguage("ar");
    const ar = i18n.t("notifKind.team_message", { child: "Élève Démo B" });
    expect(ar).toBe("رسالة جديدة من الفريق التربوي (⁨Élève Démo B⁩)");
    expect(ar.indexOf("⁨")).toBeLessThan(ar.indexOf("Élève"));
  });
});

describe("appointment card renders date and time as separate isolated parts", () => {
  it("uses <bdi> for date, time and names", async () => {
    render(<I18nextProvider i18n={i18n}><MemoryRouter initialEntries={["/portal/parent"]}><Routes><Route path="portal/parent/*" element={<ParentPortal />} /></Routes></MemoryRouter></I18nextProvider>);
    const heading = await screen.findByRole("heading", { name: "Prochain rendez-vous" });
    const card = heading.closest("section")!;
    const parts = [...card.querySelectorAll("bdi")].map((b) => b.textContent);
    expect(parts.some((p) => /^\d{2}:\d{2}$/.test(p ?? ""))).toBe(true);   // time on its own
    expect(parts.some((p) => /2026/.test(p ?? ""))).toBe(true);             // date on its own
    expect(card.textContent).not.toMatch(/PM|AM/);
  });
  it("lists the children as flowing rows (no card grid) and links each to its profile", async () => {
    render(<I18nextProvider i18n={i18n}><MemoryRouter initialEntries={["/portal/parent"]}><Routes><Route path="portal/parent/*" element={<ParentPortal />} /></Routes></MemoryRouter></I18nextProvider>);
    const list = (await screen.findByRole("region", { name: "Mes enfants" })).querySelector("ul")!;
    expect(list.querySelectorAll("li").length).toBe(3);
    expect(list.querySelector("a")?.getAttribute("href")).toMatch(/\/portal\/parent\/children\//);
    expect(list.className).not.toMatch(/grid/);
  });
});

describe("mobile search", () => {
  it("has an accessible icon button that opens the field, focuses it, and Escape closes and restores focus", async () => {
    const onSearch = vi.fn();
    render(<I18nextProvider i18n={i18n}><SearchBar onSearch={onSearch} /></I18nextProvider>);
    const opener = screen.getByRole("button", { name: "Rechercher" });
    expect(opener).toHaveAttribute("aria-expanded", "false");
    expect(opener).toHaveAttribute("aria-controls", "athar-search");
    opener.focus();
    await userEvent.keyboard("{Enter}");
    expect(opener).toHaveAttribute("aria-expanded", "true");
    const field = screen.getByRole("searchbox", { name: "Rechercher" });
    await waitFor(() => expect(field).toHaveFocus());
    await userEvent.type(field, "abc");
    expect(onSearch).toHaveBeenLastCalledWith("abc");
    await userEvent.keyboard("{Escape}");
    expect(opener).toHaveAttribute("aria-expanded", "false");
    await waitFor(() => expect(opener).toHaveFocus());
    expect(onSearch).toHaveBeenLastCalledWith(""); // closing clears the filter
  });
  it("does not steal focus on mount", () => {
    render(<I18nextProvider i18n={i18n}><SearchBar /></I18nextProvider>);
    expect(document.body).toHaveFocus();
  });
  it("has a labelled close button", async () => {
    render(<I18nextProvider i18n={i18n}><SearchBar /></I18nextProvider>);
    expect(screen.getByRole("button", { name: "Fermer la recherche" })).toBeInTheDocument();
  });
});

describe("demo banner", () => {
  it("compact variant tightens vertical padding on small screens but keeps the warning tone and text", () => {
    render(<Alert tone="warning" compact>Données de démonstration : aucune information réelle sur des élèves.</Alert>);
    const note = screen.getByRole("note");
    expect(note.className).toContain("py-1");
    expect(note.className).toContain("sm:py-2");
    expect(note.className).toContain("bg-marigold-tint");
    expect(note).toHaveTextContent("aucune information réelle");
  });
});
