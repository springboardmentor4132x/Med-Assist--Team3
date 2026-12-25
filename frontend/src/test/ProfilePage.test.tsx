import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { ProfilePage } from "../pages/ProfilePage";
import { getMyAuditLogsRequest, getMyProfileRequest } from "../services/api";

vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => <nav aria-label="Main navigation" /> }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ user: { role: "patient" }, updateUser: vi.fn(), setSessionNotice: vi.fn() }) }));
vi.mock("../services/api", async (importOriginal) => ({
  ...await importOriginal<typeof import("../services/api")>(),
  getMyProfileRequest: vi.fn(), getMyAuditLogsRequest: vi.fn(),
}));

it("distinguishes unavailable sign-in activity from an empty history and retries independently", async () => {
  vi.mocked(getMyProfileRequest).mockResolvedValue({ id: 1, full_name: "QA patient", email: "qa@example.com",
    role: "patient", is_active: true, last_login_at: null, created_at: "2026-12-25T00:00:00Z", updated_at: "2026-12-25T00:00:00Z" });
  vi.mocked(getMyAuditLogsRequest).mockRejectedValueOnce(new Error("offline")).mockResolvedValueOnce([]);
  render(<MemoryRouter><ProfilePage /></MemoryRouter>);
  expect(await screen.findByRole("alert")).toHaveTextContent("Sign-in activity could not be loaded.");
  expect(screen.queryByText(/No recent sign-in activity/)).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Edit Profile" }));
  fireEvent.change(screen.getByLabelText("Full Name"), { target: { value: "Unsaved name" } });
  await userEvent.click(screen.getByRole("button", { name: "Retry sign-in activity" }));
  expect(await screen.findByText(/No recent sign-in activity/)).toBeInTheDocument();
  expect(screen.getByLabelText("Full Name")).toHaveValue("Unsaved name");
  expect(getMyProfileRequest).toHaveBeenCalledTimes(1);
});
