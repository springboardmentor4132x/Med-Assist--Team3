import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { PatientAccessPage } from "../pages/PatientAccessPage";
import { ApiError } from "../services/api";
import {
  fetchAccessEntries,
  fetchAccessStatus,
  grantProviderAccess,
  revokeProviderAccess,
  updateProviderApproval,
} from "../services/patientAccess";

const auth = vi.hoisted(() => ({ role: "patient", id: 1 }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ user: auth }) }));
vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => null }));
vi.mock("../services/patientAccess", () => ({
  ACCESS_PAGE_SIZE: 25,
  fetchAccessEntries: vi.fn(),
  fetchAccessStatus: vi.fn(),
  grantProviderAccess: vi.fn(),
  revokeProviderAccess: vi.fn(),
  updateProviderApproval: vi.fn(),
}));

const provider = {
  id: 8,
  full_name: "Synthetic Provider",
  email: "provider@example.com",
  role: "doctor" as const,
  provider_approved: true,
};
function mount() {
  return render(
    <MemoryRouter>
      <PatientAccessPage />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.resetAllMocks();
  auth.role = "patient";
  vi.mocked(fetchAccessStatus).mockImplementation(async () => ({
    role: auth.role,
    provider_approved: true,
  }));
  vi.mocked(fetchAccessEntries).mockResolvedValue([]);
});

it("lets a patient grant and revoke provider access with accurate feedback", async () => {
  vi.mocked(fetchAccessEntries)
    .mockResolvedValueOnce([])
    .mockResolvedValueOnce([provider])
    .mockResolvedValueOnce([]);
  vi.mocked(grantProviderAccess).mockResolvedValue(provider);
  vi.mocked(revokeProviderAccess).mockResolvedValue(undefined);
  mount();
  await userEvent.type(
    await screen.findByLabelText("Provider email"),
    "PROVIDER@example.com",
  );
  await userEvent.click(screen.getByRole("button", { name: "Grant access" }));
  expect(grantProviderAccess).toHaveBeenCalledWith("provider@example.com");
  await userEvent.click(
    await screen.findByRole("button", {
      name: "Revoke access for Synthetic Provider",
    }),
  );
  expect(revokeProviderAccess).toHaveBeenCalledWith(8);
  expect(
    await screen.findByText("Provider access revoked."),
  ).toBeInTheDocument();
  await waitFor(() =>
    expect(
      screen.queryByRole("button", {
        name: "Revoke access for Synthetic Provider",
      }),
    ).not.toBeInTheDocument(),
  );
});

it("keeps unapproved providers out of the patient directory", async () => {
  auth.role = "doctor";
  vi.mocked(fetchAccessStatus).mockResolvedValue({
    role: "doctor",
    provider_approved: false,
  });
  mount();
  expect(
    await screen.findByRole("heading", {
      name: "Administrator approval pending",
    }),
  ).toBeInTheDocument();
  expect(fetchAccessEntries).not.toHaveBeenCalled();
  expect(screen.queryByLabelText("Provider email")).not.toBeInTheDocument();
});

it("shows only the authorized patient directory for an approved provider", async () => {
  auth.role = "clinic";
  vi.mocked(fetchAccessEntries).mockResolvedValue([
    { id: 11, full_name: "Synthetic Patient" },
  ]);
  mount();
  expect(await screen.findByText("Synthetic Patient")).toBeInTheDocument();
  expect(fetchAccessEntries).toHaveBeenCalledWith("patients", 0);
  expect(
    screen.getByRole("link", { name: "Open patient lookup" }),
  ).toHaveAttribute("href", "/patient-history?patient_id=11");
});

it("lets an administrator approve a provider while explaining patient consent", async () => {
  auth.role = "admin";
  vi.mocked(fetchAccessEntries)
    .mockResolvedValueOnce([{ ...provider, provider_approved: false }])
    .mockResolvedValueOnce([provider]);
  vi.mocked(updateProviderApproval).mockResolvedValue(provider);
  mount();
  await userEvent.click(
    await screen.findByRole("button", { name: "Approve Synthetic Provider" }),
  );
  expect(updateProviderApproval).toHaveBeenCalledWith(8, true);
  expect(
    await screen.findByText(
      "Provider approved. Patient permission is still required.",
    ),
  ).toBeInTheDocument();
  expect(
    await screen.findByRole("button", {
      name: "Revoke approval for Synthetic Provider",
    }),
  ).toBeInTheDocument();
});

it("shows a failed grant without claiming records were shared", async () => {
  vi.mocked(grantProviderAccess).mockRejectedValue(
    new ApiError("No approved provider was found for that email address.", 404),
  );
  mount();
  await userEvent.type(
    await screen.findByLabelText("Provider email"),
    "pending@example.com",
  );
  await userEvent.click(screen.getByRole("button", { name: "Grant access" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "No approved provider was found",
  );
  expect(
    screen.queryByText("Provider access granted."),
  ).not.toBeInTheDocument();
});

it("can recover from an access-status loading error", async () => {
  vi.mocked(fetchAccessStatus)
    .mockRejectedValueOnce(new Error("Service temporarily unavailable"))
    .mockResolvedValueOnce({ role: "patient", provider_approved: false });
  mount();
  await userEvent.click(
    await screen.findByRole("button", { name: "Retry access details" }),
  );
  expect(
    await screen.findByRole("heading", { name: "Providers with access" }),
  ).toBeInTheDocument();
});
