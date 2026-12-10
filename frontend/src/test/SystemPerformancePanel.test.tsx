import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { SystemPerformancePanel } from "../components/SystemPerformancePanel";
import { fetchSystemPerformance } from "../services/analytics";
import type { SystemPerformance } from "../types/analytics";

vi.mock("../services/analytics", () => ({ fetchSystemPerformance: vi.fn() }));
const fixture: SystemPerformance = {
  generated_at: "2026-12-10T12:00:00Z",
  worker_id: "example-worker",
  process_started_at: "2026-12-10T11:00:00Z",
  uptime_seconds: 3600,
  window_minutes: 15,
  observation_seconds: 900,
  sample_capacity: 10000,
  sample_limited: false,
  capacity_drops_since_start: 0,
  requests: 0,
  client_errors: 0,
  server_errors: 0,
  server_error_percent: null,
  requests_per_minute: 0,
  mean_ms: null,
  p50_ms: null,
  p95_ms: null,
  statuses: [],
  endpoints: [],
  other_endpoint_requests: 0,
  readiness: {
    database: "available",
    model_artifacts: "verified",
    model_name: "Example model",
    status: "available",
    note: "Checksum checks only; no clinical validation.",
  },
  notes: ["This worker only; observations reset on restart."],
};
beforeEach(() =>
  vi.mocked(fetchSystemPerformance).mockReset().mockResolvedValue(fixture),
);
afterEach(cleanup);
it("does not invent latency for empty samples and uses a separate rolling window", async () => {
  const actions = userEvent.setup();
  render(<SystemPerformancePanel />);
  expect(await screen.findByText("Retained API requests")).toBeInTheDocument();
  expect(
    screen.getByText("No API responses observed in this window."),
  ).toBeInTheDocument();
  expect(screen.getAllByText("No samples").length).toBeGreaterThan(0);
  expect(
    screen.getByText("This worker only; observations reset on restart."),
  ).toBeInTheDocument();
  await actions.selectOptions(
    screen.getByLabelText("Rolling observation window"),
    "5",
  );
  await waitFor(() =>
    expect(fetchSystemPerformance).toHaveBeenLastCalledWith(5),
  );
  await screen.findByText("Retained API requests");
  await actions.click(
    screen.getByRole("button", { name: "Refresh monitoring" }),
  );
  await waitFor(() => expect(fetchSystemPerformance).toHaveBeenCalledTimes(3));
});
it("shows monitoring failures, degraded checks and sample limits honestly", async () => {
  vi.mocked(fetchSystemPerformance).mockRejectedValueOnce(
    new Error("Monitoring unavailable"),
  );
  vi.mocked(fetchSystemPerformance).mockResolvedValue({
    ...fixture,
    sample_limited: true,
    requests_per_minute: null,
    requests: 7,
    readiness: {
      ...fixture.readiness,
      status: "degraded",
      database: "unavailable",
    },
  });
  const actions = userEvent.setup();
  render(<SystemPerformancePanel />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Monitoring unavailable",
  );
  expect(screen.queryByText("Retained API requests")).not.toBeInTheDocument();
  await actions.click(
    screen.getByRole("button", { name: "Retry this section" }),
  );
  expect(await screen.findByText("7")).toBeInTheDocument();
  expect(screen.getByText(/The sample limit was reached/)).toBeInTheDocument();
  expect(
    screen.getByText(/A connectivity or artifact check is unavailable/),
  ).toBeInTheDocument();
  expect(
    screen.getByText("Unavailable or collecting samples"),
  ).toBeInTheDocument();
});
