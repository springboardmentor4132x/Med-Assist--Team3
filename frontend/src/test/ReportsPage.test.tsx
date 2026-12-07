import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { ReportsPage } from "../pages/ReportsPage";
import {
  createDiseaseReport,
  createPatientSummary,
  createRiskReport,
  fetchReport,
  fetchReports,
  fetchReportSources,
  REPORT_PAGE_SIZE,
} from "../services/reports";
import type { ReportSourceItem } from "../types/reports";
import { reportFixture } from "./reportFixtures";

const auth = vi.hoisted(() => ({ user: { id: 1, role: "patient" } }));
vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => null }));
vi.mock("../context/AuthContext", () => ({ useAuth: () => auth }));
vi.mock("../services/reports", () => ({
  REPORT_PAGE_SIZE: 20,
  createDiseaseReport: vi.fn(),
  createRiskReport: vi.fn(),
  createPatientSummary: vi.fn(),
  fetchReports: vi.fn(),
  fetchReportSources: vi.fn(),
  fetchReportDownload: vi.fn(),
  fetchReport: vi.fn(),
}));
const symptom: ReportSourceItem = {
  id: 1,
  kind: "symptom_assessment",
  recorded_at: "2026-12-04T10:00:00Z",
  label: "Cough",
};
const risk: ReportSourceItem = {
  id: 12,
  kind: "risk_assessment",
  recorded_at: "2026-12-07T10:00:00Z",
  label: "High",
};
const reportPage = () =>
  Array.from({ length: REPORT_PAGE_SIZE }, (_, index) => ({
    ...reportFixture,
    id: `initial-${index}`,
    title: `Saved report ${index}`,
  }));
function renderPage() {
  return render(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.resetAllMocks();
  auth.user = { id: 1, role: "patient" };
  vi.mocked(fetchReports).mockResolvedValue([]);
  vi.mocked(fetchReportSources).mockImplementation((_id, kind) =>
    Promise.resolve(kind === "symptom_assessment" ? [symptom] : []),
  );
});

it("generates from the chosen source and shows the saved result and provenance", async () => {
  vi.mocked(createDiseaseReport).mockResolvedValue(reportFixture);
  renderPage();
  await userEvent.click(
    await screen.findByRole("button", { name: "Generate report" }),
  );
  expect(createDiseaseReport).toHaveBeenCalledWith(1);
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
  renderPage();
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

it("shows a genuine empty source state and symptom-check link", async () => {
  vi.mocked(fetchReportSources).mockResolvedValue([]);
  renderPage();
  expect(await screen.findByText(/no saved symptom checks/i)).toBeVisible();
  expect(
    screen.getByRole("link", { name: "Check your symptoms" }),
  ).toHaveAttribute("href", "/symptoms");
  expect(
    screen.queryByRole("button", { name: "Generate report" }),
  ).not.toBeInTheDocument();
});

it("generates the chosen saved risk assessment", async () => {
  vi.mocked(fetchReportSources).mockImplementation((_id, kind) =>
    Promise.resolve(kind === "symptom_assessment" ? [symptom] : [risk]),
  );
  vi.mocked(createRiskReport).mockResolvedValue({
    ...reportFixture,
    report_type: "risk_assessment",
    title: "Risk assessment report",
  });
  renderPage();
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
  expect(createRiskReport).toHaveBeenCalledWith(12);
  expect(createDiseaseReport).not.toHaveBeenCalled();
  expect(await screen.findByRole("article")).toHaveTextContent(
    "Risk assessment report",
  );
});

it("retains source failures after a different report succeeds and lets the patient retry", async () => {
  vi.mocked(fetchReportSources).mockImplementation((_id, kind) =>
    kind === "symptom_assessment"
      ? Promise.resolve([symptom])
      : Promise.reject(new Error("Offline")),
  );
  vi.mocked(createDiseaseReport).mockResolvedValue(reportFixture);
  renderPage();
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Risk assessment history could not be loaded",
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Generate report" }),
  );
  expect(await screen.findByRole("article")).toBeVisible();
  expect(screen.getByRole("alert")).toHaveTextContent(
    "Risk assessment history could not be loaded",
  );
  await userEvent.selectOptions(
    screen.getByRole("combobox", { name: "Report type" }),
    "risk_assessment",
  );
  expect(
    screen.queryByText(/no saved risk assessments/i),
  ).not.toBeInTheDocument();
  expect(screen.getByText(/source records are unavailable/i)).toBeVisible();
  vi.mocked(fetchReportSources).mockResolvedValue([risk]);
  await userEvent.click(
    screen.getByRole("button", { name: "Retry risk assessment history" }),
  );
  await waitFor(() =>
    expect(screen.queryByRole("alert")).not.toBeInTheDocument(),
  );
  expect(
    screen.getByRole("combobox", { name: "Saved risk assessment" }),
  ).toHaveValue("12");
});

it("creates a patient summary without any saved assessments", async () => {
  vi.mocked(fetchReportSources).mockResolvedValue([]);
  vi.mocked(createPatientSummary).mockResolvedValue({
    ...reportFixture,
    report_type: "patient_summary",
    title: "Patient health summary",
  });
  renderPage();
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

it("loads older reports and keeps the correct offset after a new report is generated", async () => {
  vi.mocked(fetchReports)
    .mockResolvedValueOnce(reportPage())
    .mockResolvedValueOnce([
      { ...reportFixture, id: "older", title: "Older saved report" },
    ]);
  vi.mocked(createDiseaseReport).mockResolvedValue(reportFixture);
  renderPage();
  await userEvent.click(
    await screen.findByRole("button", { name: "Generate report" }),
  );
  expect(
    await screen.findByText("21 reports loaded, newest first."),
  ).toBeVisible();
  await userEvent.click(
    screen.getByRole("button", { name: "Load older reports" }),
  );
  expect(await screen.findByText("Older saved report")).toBeVisible();
  expect(fetchReports).toHaveBeenLastCalledWith(1, 21);
  expect(screen.getByText("22 reports loaded, newest first.")).toBeVisible();
  expect(
    screen.queryByRole("button", { name: "Load older reports" }),
  ).not.toBeInTheDocument();
});

it("keeps already loaded reports after pagination fails and retries the same page", async () => {
  vi.mocked(fetchReports)
    .mockResolvedValueOnce(reportPage())
    .mockRejectedValueOnce(new Error("History offline"))
    .mockResolvedValueOnce([
      { ...reportFixture, id: "older", title: "Older saved report" },
    ]);
  renderPage();
  await userEvent.click(
    await screen.findByRole("button", { name: "Load older reports" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent("History offline");
  expect(screen.getByText("Saved report 0")).toBeVisible();
  await userEvent.click(
    screen.getByRole("button", { name: "Retry loading older reports" }),
  );
  expect(await screen.findByText("Older saved report")).toBeVisible();
  expect(fetchReports).toHaveBeenLastCalledWith(1, 20);
});

it("loads and generates reports from older source checks", async () => {
  const sources = Array.from({ length: REPORT_PAGE_SIZE }, (_, index) => ({
    ...symptom,
    id: index + 1,
  }));
  vi.mocked(fetchReportSources).mockImplementation((_id, kind, offset = 0) =>
    Promise.resolve(
      kind === "risk_assessment"
        ? []
        : offset === 0
          ? sources
          : [{ ...symptom, id: 21, label: "Older cough check" }],
    ),
  );
  vi.mocked(createDiseaseReport).mockResolvedValue(reportFixture);
  renderPage();
  await userEvent.click(
    await screen.findByRole("button", { name: "Load older symptom checks" }),
  );
  expect(
    await screen.findByRole("option", { name: /older cough check/i }),
  ).toBeInTheDocument();
  await userEvent.selectOptions(
    screen.getByRole("combobox", { name: "Saved symptom check" }),
    "21",
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Generate report" }),
  );
  expect(createDiseaseReport).toHaveBeenCalledWith(21);
  expect(fetchReportSources).toHaveBeenCalledWith(1, "symptom_assessment", 20);
});

it("clears old patient data and ignores a pending response after the signed-in user changes", async () => {
  let complete!: (value: typeof reportFixture) => void;
  vi.mocked(fetchReports).mockResolvedValue([reportFixture]);
  vi.mocked(fetchReport).mockReturnValue(
    new Promise((resolve) => {
      complete = resolve;
    }),
  );
  const view = renderPage();
  await userEvent.click(
    await screen.findByRole("button", {
      name: /open disease prediction report/i,
    }),
  );
  auth.user = { id: 2, role: "doctor" };
  view.rerender(
    <MemoryRouter>
      <ReportsPage />
    </MemoryRouter>,
  );
  await act(async () => {
    complete(reportFixture);
  });
  expect(screen.queryByRole("article")).not.toBeInTheDocument();
  expect(
    screen.queryByText("Saved reports for patient #1"),
  ).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Load patient reports" }),
  ).toBeVisible();
});
