import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { I18nextProvider } from "react-i18next";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import i18n from "../i18n";
import { routeForRole } from "../session/authService";
import { ForgotPassword } from "./ForgotPassword";
import { Login } from "./Login";

const wrap = (ui: React.ReactElement) => render(<I18nextProvider i18n={i18n}><MemoryRouter>{ui}</MemoryRouter></I18nextProvider>);

describe("Login", () => {
  it("has email, password, show/hide, forgot password and a language selector", () => {
    wrap(<Login />);
    expect(screen.getByLabelText("Adresse e-mail")).toBeInTheDocument();
    expect(screen.getByLabelText("Mot de passe")).toHaveAttribute("type", "password");
    expect(screen.getByRole("link", { name: "Mot de passe oublié ?" })).toHaveAttribute("href", "/forgot-password");
    expect(screen.getByLabelText("Langue")).toBeInTheDocument();
    expect(screen.getAllByAltText("ATHAR أثر").length).toBeGreaterThan(0); // official logo (desktop panel + compact mobile header)
  });

  it("offers NO manual role selection and NO public registration", () => {
    wrap(<Login />);
    expect(screen.queryByRole("radio")).not.toBeInTheDocument();
    expect(screen.queryByText(/parent \/ personnel|je suis|espace staff/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /créer un compte|inscription|s'inscrire/i })).not.toBeInTheDocument();
    expect(screen.getAllByRole("combobox")).toHaveLength(1); // only the language selector
  });

  it("toggles password visibility with an accessible control", async () => {
    wrap(<Login />);
    const pw = screen.getByLabelText("Mot de passe");
    await userEvent.click(screen.getByRole("button", { name: "Afficher le mot de passe" }));
    expect(pw).toHaveAttribute("type", "text");
    expect(screen.getByRole("button", { name: "Masquer le mot de passe" })).toHaveAttribute("aria-pressed", "true");
  });

  it("validates fields before submitting", async () => {
    wrap(<Login />);
    await userEvent.click(screen.getByRole("button", { name: "Se connecter" }));
    expect(screen.getByText("Saisissez votre adresse e-mail.")).toBeInTheDocument();
    expect(screen.getByText("Saisissez votre mot de passe.")).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "pas-un-email");
    await userEvent.click(screen.getByRole("button", { name: "Se connecter" }));
    expect(screen.getByText("Adresse e-mail invalide.")).toBeInTheDocument();
  });

  it("does NOT fake authentication: a valid-looking login reports the service is unavailable", async () => {
    wrap(<Login />);
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "parent@example.test");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "x");
    await userEvent.click(screen.getByRole("button", { name: "Se connecter" }));
    expect(await screen.findByText(/service d'authentification n'est pas encore connecté/)).toBeInTheDocument();
  });

  it("renders in Arabic", async () => {
    await i18n.changeLanguage("ar");
    wrap(<Login />);
    expect(screen.getByLabelText("البريد الإلكتروني")).toBeInTheDocument();
    expect(document.documentElement.dir).toBe("rtl");
  });
});

describe("role-based redirection (role comes from the backend result)", () => {
  it("sends parents to the parent portal and staff categories to the staff portal", () => {
    expect(routeForRole("parent")).toBe("/portal/parent");
    for (const r of ["teacher", "supervisor", "medical", "social_counselor"] as const) expect(routeForRole(r)).toBe("/portal/staff");
  });
});

describe("ForgotPassword", () => {
  it("sends nothing and says so", async () => {
    wrap(<ForgotPassword />);
    await userEvent.type(screen.getByLabelText("Adresse e-mail"), "a@b.test");
    await userEvent.click(screen.getByRole("button", { name: "Envoyer" }));
    expect(screen.getByRole("status")).toHaveTextContent("Aucune demande n'a été envoyée");
  });
});
