import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SymptomAnalyticsPanel } from "../components/SymptomAnalyticsPanel";
import { fetchSymptomAnalytics } from "../services/analytics";
import type { AnalyticsFilters, SymptomAnalytics } from "../types/analytics";

vi.mock("../services/analytics", () => ({ fetchSymptomAnalytics: vi.fn() }));
const filters: AnalyticsFilters = {
  start_date: "2026-01-01",
  end_date: "2026-01-02",
  scope: "patient",
  patient_id: 1,
};
const fixture: SymptomAnalytics = {
  generated_at: "2026-01-02T12:00:00Z",
  period: {
    start_date: filters.start_date,
    end_date: filters.end_date,
    time_zone: "UTC",
  },
  scope: { kind: "patient", patient_id: 1 },
  notes: ["Zero activity does not mean zero symptoms."],
  saved_checks: 2,
  valid_checks: 1,
  invalid_checks: 1,
  symptom_mentions: 1,
  symptoms: [{ key: "cough", label: "Cough", count: 1 }],
  categories: [],
  severities: [{ key: "moderate", label: "Moderate", count: 1 }],
  daily: [
    { date: "2026-01-01", count: 1 },
    { date: "2026-01-02", count: 0 },
  ],
};
beforeEach(() =>
  vi.mocked(fetchSymptomAnalytics).mockReset().mockResolvedValue(fixture),
);
afterEach(cleanup);
it("shows saved symptom frequencies, exclusions and exact zero-day counts", async () => {
  const actions = userEvent.setup();
  render(<SymptomAnalyticsPanel filters={filters} revision={0} />);
  expect(await screen.findByText("Cough")).toBeInTheDocument();
  expect(screen.getByRole("alert")).toHaveTextContent(
    "1 incomplete checks were excluded",
  );
  expect(
    screen.getByText("Zero activity does not mean zero symptoms."),
  ).toBeInTheDocument();
  await actions.click(
    screen.getByRole("button", { name: "View daily values" }),
  );
  expect(screen.getByRole("table")).toHaveTextContent("2026-01-02");
  expect(screen.getByRole("table")).toHaveTextContent("0");
});
it("retries a failed symptom section without claiming an empty history", async () => {
  vi.mocked(fetchSymptomAnalytics).mockRejectedValueOnce(
    new Error("Symptom history unavailable"),
  );
  const actions = userEvent.setup();
  render(<SymptomAnalyticsPanel filters={filters} revision={0} />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Symptom history unavailable",
  );
  expect(
    screen.queryByText("No valid saved symptom checks in this period."),
  ).not.toBeInTheDocument();
  await actions.click(
    screen.getByRole("button", { name: "Retry this section" }),
  );
  expect(await screen.findByText("Cough")).toBeInTheDocument();
});
