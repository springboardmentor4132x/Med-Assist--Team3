import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { AppNavbar } from "../components/AppNavbar";

const auth = vi.hoisted(() => ({ role: "patient" }));
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    user: { full_name: "Demo account", email: "account@example.test", role: auth.role },
    logout: vi.fn().mockResolvedValue(undefined),
  }),
}));

beforeEach(() => { auth.role = "patient"; });

it("opens mobile navigation and closes it after a patient chooses a page", async () => {
  render(<MemoryRouter><AppNavbar /></MemoryRouter>);
  expect(screen.getByRole("button", { name: "Open menu", expanded: false })).toBeInTheDocument();
  expect(screen.queryByRole("navigation", { name: "Mobile navigation" })).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Open menu" }));
  expect(screen.getByRole("button", { name: "Close menu", expanded: true })).toBeInTheDocument();
  const navigation = screen.getByRole("navigation", { name: "Mobile navigation" });
  const historyLink = within(navigation).getByRole("link", { name: "Health history" });
  expect(historyLink).toHaveAttribute("href", "/medical-history");
  await userEvent.click(historyLink);
  expect(screen.queryByRole("navigation", { name: "Mobile navigation" })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Open menu", expanded: false })).toBeInTheDocument();
});

it("dismisses mobile navigation with Escape and restores focus to the menu button", async () => {
  render(<MemoryRouter><AppNavbar /></MemoryRouter>);
  await userEvent.click(screen.getByRole("button", { name: "Open menu" }));
  await userEvent.tab();
  await userEvent.keyboard("{Escape}");
  expect(screen.queryByRole("navigation", { name: "Mobile navigation" })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Open menu" })).toHaveFocus();
});

it.each(["doctor", "clinic", "admin"])("shows patient access instead of personal symptom checks for %s", async role => {
  auth.role = role;
  render(<MemoryRouter><AppNavbar /></MemoryRouter>);
  expect(screen.queryByRole("link", { name: "Check symptoms" })).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Patient access" })).toHaveAttribute("href", "/patient-access");
  await userEvent.click(screen.getByRole("button", { name: "Open menu" }));
  const navigation = within(screen.getByRole("navigation", { name: "Mobile navigation" }));
  expect(navigation.queryByRole("link", { name: "Check symptoms" })).not.toBeInTheDocument();
  expect(navigation.getByRole("link", { name: "Patient access" })).toHaveAttribute("href", "/patient-access");
});
