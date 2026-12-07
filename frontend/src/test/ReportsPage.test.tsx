import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { ReportsPage } from "../pages/ReportsPage";
import {
  createDiseaseReport,
  createRiskReport,
  createPatientSummary,
  fetchRiskReportSources,
  fetchReports,
} from "../services/reports";
import { fetchMySymptomAssessments } from "../services/symptoms";
import { assessmentFixture } from "./uiFixtures";
import { reportFixture } from "./reportFixtures";

vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => null }));
vi.mock("../context/AuthContext", () => ({
  useAuth: () => ({ user: { id: 1, role: "patient" } }),
}));
vi.mock("../services/reports", () => ({
  createDiseaseReport: vi.fn(),
  createRiskReport: vi.fn(),
  createPatientSummary: vi.fn(),
  fetchRiskReportSources: vi.fn(),
  fetchReports: vi.fn(),
  fetchReportDownload: vi.fn(),
  fetchReport: vi.fn(),
}));
vi.mock("../services/symptoms", () => ({
  fetchMySymptomAssessments: vi.fn(),
  fetchPatientSymptomAssessments: vi.fn(),
}));

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(fetchReports).mockResolvedValue([]);
  vi.mocked(fetchRiskReportSources).mockResolvedValue([]);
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

it("generates the selected saved risk assessment report", async () => {
  vi.mocked(fetchRiskReportSources).mockResolvedValue([
    {
      id: 12,
      user_id: 1,
      risk_score: 80,
      risk_category: "High",
      status: "categorized:high",
      contributing_factors: [],
      created_at: "2026-12-07T10:00:00Z",
    },
  ]);
  vi.mocked(createRiskReport).mockResolvedValue({
    ...reportFixture,
    report_type: "risk_assessment",
    title: "Risk assessment report",
  });
  render(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
  await userEvent.selectOptions(
    await screen.findByRole("combobox", { name: "Report type" }),
    "risk_assessment",
  );
  expect(
    screen.getByRole("combobox", { name: "Saved risk assessment" }),
  ).toHaveValue("12");
  await userEvent.click(
    screen.getByRole("button", { name: "Generate report" }),
  );
  await waitFor(() => expect(createRiskReport).toHaveBeenCalledWith(12));
  expect(createDiseaseReport).not.toHaveBeenCalled();
  expect(await screen.findByRole("article")).toHaveTextContent(
    "Risk assessment report",
  );
});

it("keeps saved reports and disease generation available if risk history fails", async () => {
  vi.mocked(fetchReports).mockResolvedValue([reportFixture]);
  vi.mocked(fetchRiskReportSources).mockRejectedValue(new Error("Offline"));
  render(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Risk assessment history could not be loaded",
  );
  expect(
    screen.getByRole("button", { name: /open disease prediction report/i }),
  ).toBeVisible();
  expect(screen.getByRole("button", { name: "Generate report" })).toBeEnabled();
});

it("creates a patient summary even when there are no saved assessments", async () => {
  vi.mocked(fetchMySymptomAssessments).mockResolvedValue([]);
  vi.mocked(createPatientSummary).mockResolvedValue({
    ...reportFixture,
    report_type: "patient_summary",
    title: "Patient health summary",
  });
  render(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
  await userEvent.selectOptions(
    await screen.findByRole("combobox", { name: "Report type" }),
    "patient_summary",
  );
  expect(
    screen.queryByRole("combobox", { name: "Saved symptom check" }),
  ).not.toBeInTheDocument();
  await userEvent.click(
    screen.getByRole("button", { name: "Generate report" }),
  );
  expect(createPatientSummary).toHaveBeenCalledWith(1);
  expect(await screen.findByRole("article")).toHaveTextContent(
    "Patient health summary",
  );
});
