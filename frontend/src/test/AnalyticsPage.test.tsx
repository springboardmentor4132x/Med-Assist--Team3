import { act, cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { AnalyticsPage } from "../pages/AnalyticsPage";
import { fetchDiseaseAnalytics } from "../services/analytics";
import type { DiseaseAnalytics } from "../types/analytics";

let user = { id: 1, role: "patient" };
vi.mock("../context/AuthContext", () => ({ useAuth: () => ({ user }) }));
vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => null }));
vi.mock("../components/SystemPerformancePanel", () => ({
  SystemPerformancePanel: () => (
    <section aria-label="System performance monitoring" />
  ),
}));
vi.mock("../components/HealthcareInsightsPanel", () => ({
  HealthcareInsightsPanel: () => null,
}));
vi.mock("../services/analytics", () => ({
  fetchDiseaseAnalytics: vi.fn(),
  fetchSymptomAnalytics: vi.fn(async () => ({
    ...emptyDiseaseAnalytics,
    notes: [],
    saved_checks: 0,
    valid_checks: 0,
    invalid_checks: 0,
    symptom_mentions: 0,
    symptoms: [],
    categories: [],
    severities: [],
  })),
}));
export const emptyDiseaseAnalytics: DiseaseAnalytics = {
  generated_at: "2026-12-10T00:00:00Z",
  period: {
    start_date: "2026-12-01",
    end_date: "2026-12-10",
    time_zone: "UTC",
  },
  scope: { kind: "patient", patient_id: 1 },
  notes: ["Possible conditions are not confirmed diagnoses."],
  saved_reports: 0,
  distinct_checks: 0,
  repeated_reports: 0,
  invalid_reports: 0,
  conditions: [],
  daily: [{ date: "2026-12-01", count: 0 }],
};
const show = () =>
  render(
    <MemoryRouter>
      <AnalyticsPage />
    </MemoryRouter>,
  );
beforeEach(() => {
  user = { id: 1, role: "patient" };
  vi.mocked(fetchDiseaseAnalytics)
    .mockReset()
    .mockResolvedValue(emptyDiseaseAnalytics);
});
afterEach(cleanup);

it("restricts monitoring controls to administrators and defaults their analytics to platform scope", async () => {
  const actions = userEvent.setup();
  const patientView = show();
  await screen.findByText("No valid saved prediction reports in this period.");
  expect(
    screen.queryByRole("region", { name: "System performance monitoring" }),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "System performance" }),
  ).not.toBeInTheDocument();
  patientView.unmount();
  user = { id: 4, role: "admin" };
  show();
  await screen.findByText("No valid saved prediction reports in this period.");
  expect(fetchDiseaseAnalytics).toHaveBeenLastCalledWith(
    expect.objectContaining({ scope: "platform" }),
  );
  await actions.click(
    screen.getByRole("button", { name: "System performance" }),
  );
  expect(
    screen.getByRole("region", { name: "System performance monitoring" }),
  ).toBeInTheDocument();
  expect(screen.queryByLabelText("Start date (UTC)")).not.toBeInTheDocument();
});

it("opens symptom trends even when the disease analytics service fails", async () => {
  vi.mocked(fetchDiseaseAnalytics).mockRejectedValueOnce(
    new Error("Prediction activity unavailable"),
  );
  const actions = userEvent.setup();
  show();
  await screen.findByRole("alert");
  await actions.click(screen.getByRole("button", { name: "Symptom trends" }));
  expect(
    await screen.findByText("No valid saved symptom checks in this period."),
  ).toBeInTheDocument();
  expect(
    screen.queryByText("Prediction activity unavailable"),
  ).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: "Symptom trends" }),
  ).toHaveAttribute("aria-pressed", "true");
});

it("rejects a reversed date range while retaining the applied scope", async () => {
  const actions = userEvent.setup();
  show();
  await screen.findByText("No valid saved prediction reports in this period.");
  const calls = vi.mocked(fetchDiseaseAnalytics).mock.calls.length;
  await actions.clear(screen.getByLabelText("Start date (UTC)"));
  await actions.type(screen.getByLabelText("Start date (UTC)"), "2026-12-20");
  await actions.clear(screen.getByLabelText("End date (UTC)"));
  await actions.type(screen.getByLabelText("End date (UTC)"), "2026-12-10");
  await actions.click(screen.getByRole("button", { name: "Apply filters" }));
  expect(screen.getByRole("alert")).toHaveTextContent("ordered date range");
  expect(fetchDiseaseAnalytics).toHaveBeenCalledTimes(calls);
});

it("loads a patient's own analytics and keeps an empty period honest", async () => {
  show();
  expect(
    await screen.findByText(
      "No valid saved prediction reports in this period.",
    ),
  ).toBeInTheDocument();
  expect(fetchDiseaseAnalytics).toHaveBeenCalledWith(
    expect.objectContaining({ patient_id: 1, scope: "patient" }),
  );
  expect(screen.queryByLabelText("Patient ID")).not.toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: "disease prediction report" }),
  ).toHaveAttribute("href", "/reports");
  expect(
    screen.getByText("Possible conditions are not confirmed diagnoses."),
  ).toBeInTheDocument();
});

it("applies inclusive UTC dates and exposes exact daily counts", async () => {
  vi.mocked(fetchDiseaseAnalytics).mockResolvedValue({
    ...emptyDiseaseAnalytics,
    saved_reports: 3,
    distinct_checks: 2,
    repeated_reports: 1,
    conditions: [
      { key: "example", label: "Example possible condition", count: 2 },
    ],
    daily: [{ date: "2026-12-01", count: 2 }],
  });
  const actions = userEvent.setup();
  show();
  await screen.findByText("Example possible condition");
  await actions.clear(screen.getByLabelText("Start date (UTC)"));
  await actions.type(screen.getByLabelText("Start date (UTC)"), "2026-12-01");
  await actions.clear(screen.getByLabelText("End date (UTC)"));
  await actions.type(screen.getByLabelText("End date (UTC)"), "2026-12-10");
  await actions.click(screen.getByRole("button", { name: "Apply filters" }));
  await waitFor(() =>
    expect(fetchDiseaseAnalytics).toHaveBeenLastCalledWith({
      patient_id: 1,
      scope: "patient",
      start_date: "2026-12-01",
      end_date: "2026-12-10",
    }),
  );
  await screen.findByText("Example possible condition");
  await actions.click(
    screen.getAllByRole("button", { name: "View daily values" })[0],
  );
  expect(screen.getByRole("table")).toHaveTextContent("2026-12-01");
  expect(screen.getByRole("img")).toHaveAccessibleName(
    /2 records across 1 UTC days/,
  );
});

it("preserves a service failure as an error and lets the user retry", async () => {
  vi.mocked(fetchDiseaseAnalytics).mockRejectedValueOnce(
    new Error("Analytics service unavailable"),
  );
  const actions = userEvent.setup();
  show();
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Analytics service unavailable",
  );
  expect(
    screen.queryByText("No valid saved prediction reports in this period."),
  ).not.toBeInTheDocument();
  await actions.click(
    screen.getByRole("button", { name: "Retry this section" }),
  );
  expect(
    await screen.findByText(
      "No valid saved prediction reports in this period.",
    ),
  ).toBeInTheDocument();
});

it("requires a patient selection for a clinician and does not keep a previous account's response", async () => {
  user = { id: 2, role: "doctor" };
  const actions = userEvent.setup();
  const view = show();
  expect(fetchDiseaseAnalytics).not.toHaveBeenCalled();
  await actions.type(screen.getByLabelText("Patient ID"), "1");
  let finish!: (value: DiseaseAnalytics) => void;
  vi.mocked(fetchDiseaseAnalytics).mockReturnValueOnce(
    new Promise((resolve) => {
      finish = resolve;
    }),
  );
  await actions.click(screen.getByRole("button", { name: "Apply filters" }));
  user = { id: 5, role: "patient" };
  view.rerender(
    <MemoryRouter>
      <AnalyticsPage />
    </MemoryRouter>,
  );
  await screen.findByText("No valid saved prediction reports in this period.");
  await act(async () =>
    finish({
      ...emptyDiseaseAnalytics,
      conditions: [{ key: "old", label: "Old patient's condition", count: 1 }],
    }),
  );
  expect(screen.queryByText("Old patient's condition")).not.toBeInTheDocument();
  expect(fetchDiseaseAnalytics).toHaveBeenLastCalledWith(
    expect.objectContaining({ patient_id: 5 }),
  );
});
