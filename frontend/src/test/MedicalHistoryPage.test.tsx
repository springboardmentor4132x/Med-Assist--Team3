import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { MedicalHistoryPage } from "../pages/MedicalHistoryPage";
import { getMyMedicalHistoryRequest, updateMyMedicalHistoryRequest } from "../services/medicalHistory";

vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => <nav aria-label="Main navigation" /> }));
vi.mock("../services/medicalHistory", () => ({
  getMyMedicalHistoryRequest: vi.fn(), updateMyMedicalHistoryRequest: vi.fn(),
}));

it("preserves saved history when loading fails and allows a safe retry", async () => {
  vi.mocked(getMyMedicalHistoryRequest).mockRejectedValueOnce(new Error("offline"))
    .mockResolvedValueOnce({ id: 1, user_id: 1, blood_group: "O+", chronic_conditions: ["Asthma"],
      allergies: ["Penicillin"], current_medications: [], past_surgeries: [], family_history: [],
      lifestyle_factors: {}, created_at: "2026-12-25T00:00:00Z", updated_at: "2026-12-25T00:00:00Z" });
  render(<MedicalHistoryPage />);
  expect(await screen.findByRole("alert")).toHaveTextContent("Failed to load medical history.");
  expect(screen.queryByRole("button", { name: "Save Medical History" })).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Edit History" })).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Retry medical history" }));
  expect(await screen.findByText("Penicillin")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Edit History" }));
  expect(screen.getByLabelText("Blood Group")).toHaveValue("O+");
  expect(screen.getByRole("button", { name: /Asthma/, pressed: true })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Remove allergy Penicillin" })).toBeInTheDocument();
  expect(updateMyMedicalHistoryRequest).not.toHaveBeenCalled();
});
