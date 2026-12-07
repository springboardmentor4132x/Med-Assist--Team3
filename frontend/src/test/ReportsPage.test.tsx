import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { ReportsPage } from "../pages/ReportsPage";
import { createDiseaseReport, fetchReports } from "../services/reports";
import { fetchMySymptomAssessments } from "../services/symptoms";
import { assessmentFixture } from "./uiFixtures";
import { reportFixture } from "./reportFixtures";

vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => null }));
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ user: { id: 1, role: "patient" } }),
}));
vi.mock("../services/reports", () => ({
  createDiseaseReport: vi.fn(),
  fetchReports: vi.fn(),
  fetchReport: vi.fn(),
}));
vi.mock("../services/symptoms", () => ({
  fetchMySymptomAssessments: vi.fn(),
  fetchPatientSymptomAssessments: vi.fn(),
}));

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(fetchReports).mockResolvedValue([]);
  vi.mocked(fetchMySymptomAssessments).mockResolvedValue([assessmentFixture]);
});

it("generates a report from the chosen source and displays the saved result and provenance", async () => {
  vi.mocked(createDiseaseReport).mockResolvedValue(reportFixture);
  render(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
  await userEvent.click(
    await screen.findByRole("button", { name: "Generate report" }),
  );
  expect(createDiseaseReport).toHaveBeenCalledWith(
    assessmentFixture.assessment_id,
  );
  expect(await screen.findByRole("article")).toHaveTextContent(
    "Example condition from the service",
  );
  expect(screen.getByRole("article")).toHaveTextContent(
    "Educational guidance only",
  );
  expect(
    screen.getByRole("region", { name: "Report sources" }),
  ).toHaveTextContent("Prediction generated at report creation");
  expect(
    screen.getByRole("button", { name: /open disease prediction report/i }),
  ).toBeVisible();
});

it("keeps generation failures visible without inventing a saved report", async () => {
  vi.mocked(createDiseaseReport).mockRejectedValue(
    new Error("Model unavailable"),
  );
  render(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
  await userEvent.click(
    await screen.findByRole("button", { name: "Generate report" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Model unavailable",
  );
  expect(screen.queryByRole("article")).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: /open disease prediction report/i }),
  ).not.toBeInTheDocument();
});

it("shows the empty source state and a symptom-check link", async () => {
  vi.mocked(fetchMySymptomAssessments).mockResolvedValue([]);
  render(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
  await waitFor(() =>
    expect(screen.getByText(/no saved symptom checks/i)).toBeVisible(),
  );
  expect(
    screen.getByRole("link", { name: "Check your symptoms" }),
  ).toHaveAttribute("href", "/symptoms");
  expect(
    screen.queryByRole("button", { name: "Generate report" }),
  ).not.toBeInTheDocument();
});
