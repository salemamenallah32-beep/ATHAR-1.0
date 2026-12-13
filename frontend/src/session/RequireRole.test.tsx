import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import { setToken } from "../api/httpClient";
import { RequireRole } from "./RequireRole";

const open = () => render(<MemoryRouter initialEntries={["/secret"]}><Routes>
  <Route path="/secret" element={<RequireRole role="admin"><p>admin area</p></RequireRole>} />
  <Route path="/login" element={<p>login page</p>} /></Routes></MemoryRouter>);

describe("RequireRole", () => {
  afterEach(() => setToken(null));
  it("sends an anonymous visitor to the login page", () => { open(); expect(screen.getByText("login page")).toBeInTheDocument(); });
  it("sends a signed-in user with another role to the login page", () => { setToken("T", "Famille", "parent", "FAM-1"); open(); expect(screen.getByText("login page")).toBeInTheDocument(); });
  it("shows the area to a backend-verified admin", () => { setToken("T", "Admin", "admin", "ADMIN-01"); open(); expect(screen.getByText("admin area")).toBeInTheDocument(); });
});
