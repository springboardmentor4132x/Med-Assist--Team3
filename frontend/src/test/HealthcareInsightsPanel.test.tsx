import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { HealthcareInsightsPanel } from "../components/HealthcareInsightsPanel";
import { fetchHealthcareInsights } from "../services/analytics";
import type { AnalyticsFilters, HealthcareInsights } from "../types/analytics";

vi.mock("../services/analytics", () => ({ fetchHealthcareInsights: vi.fn() }));
const filters: AnalyticsFilters = {
  start_date: "2026-01-01",
  end_date: "2026-01-02",
  scope: "patient",
  patient_id: 1,
};
const fixture: HealthcareInsights = {
  generated_at: "2026-01-02T12:00:00Z",
  period: {
    start_date: filters.start_date,
    end_date: filters.end_date,
    time_zone: "UTC",
  },
  scope: { kind: "patient", patient_id: 1 },
  notes: ["These counts are not health outcomes."],
  risk_records: 9,
  categorized_records: 4,
  full_risk_snapshots: 3,
  legacy_risk_records: 5,
  uncategorized_risk_records: 4,
  invalid_risk_records: 1,
  emergency_flags: 1,
  care_plans: 0,
  risk_categories: [],
  specialists: [],
  daily_care_plans: [],
  population_reference_error: null,
  population_reference: {
    source: "CDC BRFSS",
    source_url: "https://data.cdc.gov/",
    year: 2023,
    geography: "State/territory median",
    population: "Surveyed U.S. adults",
    statistic: "Not an individual probability",
    use: "Descriptive context only",
    retrieved_at: "2026-01-01T00:00:00Z",
    license: "ODbL-1.0",
    license_url: "https://opendatacommons.org/licenses/odbl/1-0/",
    indicators: [
      {
        id: "smoking",
        topic: "Current smoking",
        question: "Current smoker status?",
        response: "Yes",
        percent: 12.1,
        states_in_summary: 52,
        source_footnote: "Median reported without confidence intervals.",
      },
    ],
  },
};
beforeEach(() =>
  vi.mocked(fetchHealthcareInsights).mockReset().mockResolvedValue(fixture),
);
afterEach(cleanup);
it("separates historical care activity from attributed survey context", async () => {
  render(<HealthcareInsightsPanel filters={filters} revision={0} />);
  expect(
    await screen.findByText("Population reference: CDC BRFSS 2023"),
  ).toBeInTheDocument();
  expect(screen.getByText("Historical emergency flags")).toBeInTheDocument();
  expect(
    screen.getByText(/3 full snapshots; 5 legacy records/),
  ).toHaveTextContent("1 invalid snapshots excluded");
  expect(screen.getByText(/12.1%/)).toHaveTextContent("response: Yes");
  expect(
    screen.getByRole("link", { name: "CDC BRFSS source" }),
  ).toHaveAttribute("href", "https://data.cdc.gov/");
  expect(
    screen.getByText(
      /This reference is independent of the selected activity period/,
    ),
  ).toBeInTheDocument();
});
it("keeps activity visible when population context is unavailable and retries request failures", async () => {
  vi.mocked(fetchHealthcareInsights).mockRejectedValueOnce(
    new Error("Care activity service unavailable"),
  );
  vi.mocked(fetchHealthcareInsights).mockResolvedValue({
    ...fixture,
    population_reference: null,
    population_reference_error: "Population reference unavailable",
  });
  const actions = userEvent.setup();
  render(<HealthcareInsightsPanel filters={filters} revision={0} />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Care activity service unavailable",
  );
  await actions.click(
    screen.getByRole("button", { name: "Retry this section" }),
  );
  expect(await screen.findByText("Saved risk records")).toBeInTheDocument();
  expect(screen.getByText("9")).toBeInTheDocument();
  expect(screen.getByRole("alert")).toHaveTextContent(
    "Population reference unavailable",
  );
});
