import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { AppNavbar } from "../components/AppNavbar";

vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({
    user: { full_name: "Demo patient", email: "patient@example.test", role: "patient" },
    logout: vi.fn().mockResolvedValue(undefined),
  }),
}));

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
