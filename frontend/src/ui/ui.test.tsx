import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { I18nextProvider } from "react-i18next";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import i18n from "../i18n";
import { Avatar, initialsOf, roleForStaff } from "./Avatar";
import { ConfirmDialog } from "./Dialog";
import { DataTable } from "./DataTable";
import { TextField } from "./Fields";
import { ProgressBar } from "./ProgressBar";
import { StatusBadge } from "./StatusBadge";
import { Tabs } from "./Tabs";
import { PortalLayout, type PortalConfig } from "./PortalLayout";
import { Home } from "lucide-react";

const wrap = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18n}><MemoryRouter>{ui}</MemoryRouter></I18nextProvider>);

describe("StatusBadge / i18n", () => {
  it("shows French wording and switches to Arabic with RTL document direction", async () => {
    wrap(<StatusBadge status="attention" />);
    expect(screen.getByText("Attention requise")).toBeInTheDocument();
    await i18n.changeLanguage("ar");
    expect(document.documentElement.dir).toBe("rtl");
    expect(document.documentElement.lang).toBe("ar");
    expect(await screen.findByText("يتطلب انتباهًا")).toBeInTheDocument();
  });
});

describe("ProgressBar", () => {
  it("derives percentage from recorded actions and exposes ARIA values", () => {
    wrap(<ProgressBar completed={2} total={5} label="Progression" />);
    const bar = screen.getByRole("progressbar", { name: "Progression" });
    expect(bar).toHaveAttribute("aria-valuenow", "40");
    expect(bar).toHaveAttribute("aria-valuetext", "2 / 5");
  });
  it("never invents progress: with no recorded actions it says there is no data", () => {
    wrap(<ProgressBar completed={0} total={0} label="Progression" />);
    expect(screen.queryByRole("progressbar")).not.toBeInTheDocument();
    expect(screen.getByText(/Pas encore de données/)).toBeInTheDocument();
  });
});

describe("Avatar", () => {
  it("uses initials, including Arabic names", () => {
    expect(initialsOf("Élève Démo")).toBe("ÉD");
    expect(initialsOf("تلميذ تجريبي")).toBe("تت");
    expect(initialsOf("")).toBe("?");
    wrap(<Avatar name="Hiba Ghozzi" />);
  });
});

describe("Role avatars", () => {
  it("renders an illustration (decorative, empty alt) for a role and initials without one", () => {
    const { container } = wrap(<><Avatar name="A B" role="student" /><Avatar name="A B" role="parent" /><Avatar name="Hiba Ghozzi" /></>);
    expect(container.querySelector("[data-avatar-role=student] img")).toHaveAttribute("alt", "");
    expect(container.querySelector("[data-avatar-role=parent] img")).toBeTruthy();
    expect(screen.queryByText("AB")).not.toBeInTheDocument(); // illustrated avatars show no initials
    expect(container.textContent).toContain("HG");
  });
  it("maps staff categories to illustrations", () => {
    expect(roleForStaff("teacher")).toBe("teacher");
    expect(roleForStaff("medical")).toBe("staff");
    expect(roleForStaff("social_counselor")).toBe("staff");
    expect(roleForStaff("supervisor")).toBe("staff");
  });
});

describe("Fields", () => {
  it("links label, error and aria-invalid", () => {
    wrap(<TextField label="E-mail" error="Adresse invalide." />);
    const input = screen.getByLabelText("E-mail");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent("Adresse invalide.");
    expect(input.getAttribute("aria-describedby")).toBe(screen.getByRole("alert").id);
  });
});

describe("Tabs", () => {
  const tabs = [{ id: "a", label: "A", content: <p>one</p> }, { id: "b", label: "B", content: <p>two</p> }];
  it("moves with ArrowRight in LTR", async () => {
    wrap(<Tabs label="t" tabs={tabs} />);
    await userEvent.click(screen.getByRole("tab", { name: "A" }));
    await userEvent.keyboard("{ArrowRight}");
    expect(screen.getByRole("tab", { name: "B" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("two")).toBeVisible();
  });
  it("reverses arrow direction in RTL", async () => {
    await i18n.changeLanguage("ar");
    wrap(<Tabs label="t" tabs={tabs} />);
    await userEvent.click(screen.getByRole("tab", { name: "A" }));
    await userEvent.keyboard("{ArrowLeft}");
    expect(screen.getByRole("tab", { name: "B" })).toHaveAttribute("aria-selected", "true");
  });
});

describe("Dialog", () => {
  function Host({ onConfirm = () => {} }: { onConfirm?: () => void }) {
    const [open, setOpen] = useState(false);
    return (<>
      <button onClick={() => setOpen(true)}>open</button>
      <ConfirmDialog open={open} title="Titre" message="Message" confirmLabel="OK" onConfirm={onConfirm} onClose={() => setOpen(false)} />
    </>);
  }
  it("closes on Escape and returns focus to the opener", async () => {
    wrap(<Host />);
    const opener = screen.getByText("open");
    await userEvent.click(opener);
    expect(screen.getByRole("dialog", { name: "Titre" })).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });
  it("traps Tab inside the dialog", async () => {
    wrap(<Host />);
    await userEvent.click(screen.getByText("open"));
    const dialog = screen.getByRole("dialog");
    for (let i = 0; i < 6; i++) { await userEvent.tab(); expect(dialog).toContainElement(document.activeElement as HTMLElement); }
  });
  it("confirm calls the handler", async () => {
    const fn = vi.fn();
    wrap(<Host onConfirm={fn} />);
    await userEvent.click(screen.getByText("open"));
    await userEvent.click(within(screen.getByRole("dialog")).getByText("OK"));
    expect(fn).toHaveBeenCalledOnce();
  });
});

describe("DataTable", () => {
  it("renders a real table and a card list so phones do not scroll sideways", () => {
    wrap(<DataTable caption="Élèves" rowKey={(r: { n: string }) => r.n} rows={[{ n: "Z" }]}
      columns={[{ key: "n", header: "Nom", primary: true, cell: (r) => r.n }]} />);
    expect(document.querySelector("table")).toBeInTheDocument();
    expect(document.querySelector("ul")).toBeInTheDocument();
  });
});

describe("PortalLayout", () => {
  it("renders skip link, navigation landmark and main", () => {
    const item = { to: "/", label: "Accueil", Icon: Home };
    const cfg: PortalConfig = { nav: [item], bottomPrimary: [item], bottomMore: [], user: { name: "Démo", roleLabel: "r" }, notifications: [], onLogout: () => {} };
    render(<I18nextProvider i18n={i18n}><MemoryRouter><PortalLayout cfg={cfg} /></MemoryRouter></I18nextProvider>);
    expect(screen.getByText("Aller au contenu")).toBeInTheDocument();
    expect(screen.getByRole("main")).toBeInTheDocument();
    expect(screen.getAllByRole("navigation").length).toBeGreaterThan(0);
  });
});
