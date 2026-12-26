import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { DashboardPage } from "../pages/DashboardPage";

const auth = vi.hoisted(() => ({ role: "doctor" }));
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    user: { id: 2, full_name: "Synthetic staff", role: auth.role },
    isAuthenticated: true,
    isLoading: false,
  }),
}));
vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => null }));
vi.mock("../services/api", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../services/api")>()),
  getMyAuditLogsRequest: vi.fn().mockResolvedValue([]),
}));

it.each(["doctor", "clinic", "admin"])(
  "blocks the actual personal symptom route for %s",
  (role) => {
    auth.role = role;
    render(
      <MemoryRouter initialEntries={["/symptoms"]}>
        <AppRoutes />
      </MemoryRouter>,
    );
    expect(
      screen.getByRole("heading", { name: "Access Restricted" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Check your symptoms" }),
    ).not.toBeInTheDocument();
  },
);

it("offers patient access rather than a failing personal assessment on the staff dashboard", () => {
  auth.role = "doctor";
  render(
    <MemoryRouter>
      <DashboardPage />
    </MemoryRouter>,
  );
  expect(
    screen.getByRole("button", { name: "Manage patient access" }),
  ).toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "Check symptoms" }),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "Start a check" }),
  ).not.toBeInTheDocument();
});
