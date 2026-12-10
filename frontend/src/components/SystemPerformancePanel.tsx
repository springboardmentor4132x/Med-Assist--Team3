import { useState } from "react";
import { useAnalyticsResource } from "../hooks/useAnalyticsResource";
import { fetchSystemPerformance } from "../services/analytics";
import { CountBars, Stat } from "./AnalyticsCharts";
import { AnalyticsPanelState } from "./DiseaseAnalyticsPanel";

const milliseconds = (value: number | null) =>
  value === null ? "No samples" : `${value.toFixed(2)} ms`;

function PerformanceWindow({ minutes }: { minutes: number }) {
  const [revision, setRevision] = useState(0);
  const resource = useAnalyticsResource(
    minutes,
    revision,
    fetchSystemPerformance,
  );
  const data = resource.data;
  return (
    <>
      <button
        type="button"
        disabled={resource.loading}
        onClick={() => setRevision((old) => old + 1)}
        className="min-h-11 rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50"
      >
        Refresh monitoring
      </button>
      <AnalyticsPanelState {...resource} />
      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Retained API requests" value={data.requests} />
            <Stat label="Server errors (5xx)" value={data.server_errors} />
            <Stat
              label="Median response time"
              value={milliseconds(data.p50_ms)}
            />
            <Stat
              label="95th percentile response time"
              value={milliseconds(data.p95_ms)}
            />
          </div>
          <dl className="grid gap-3 rounded-xl bg-slate-50 p-4 text-base text-slate-700 sm:grid-cols-2">
            <div>
              <dt className="font-semibold">Database connectivity</dt>
              <dd>{data.readiness.database}</dd>
            </div>
            <div>
              <dt className="font-semibold">Model artifacts</dt>
              <dd>
                {data.readiness.model_artifacts}
                {data.readiness.model_name
                  ? `: ${data.readiness.model_name}`
                  : ""}
              </dd>
            </div>
            <div>
              <dt className="font-semibold">Requests per minute</dt>
              <dd>
                {data.requests_per_minute === null
                  ? "Unavailable or collecting samples"
                  : data.requests_per_minute.toFixed(2)}
              </dd>
            </div>
            <div>
              <dt className="font-semibold">Server error percentage</dt>
              <dd>
                {data.server_error_percent === null
                  ? "No samples"
                  : `${data.server_error_percent.toFixed(2)}%`}
              </dd>
            </div>
            <div>
              <dt className="font-semibold">Client responses (4xx)</dt>
              <dd>{data.client_errors}</dd>
            </div>
            <div>
              <dt className="font-semibold">Mean response time</dt>
              <dd>{milliseconds(data.mean_ms)}</dd>
            </div>
          </dl>
          {data.readiness.status === "degraded" && (
            <p
              role="alert"
              className="rounded-lg bg-amber-50 p-3 text-base text-amber-950"
            >
              A connectivity or artifact check is unavailable. Review the
              service status above.
            </p>
          )}
          {data.sample_limited && (
            <p
              role="alert"
              className="rounded-lg bg-amber-50 p-3 text-base text-amber-950"
            >
              The sample limit was reached. Counts and latency describe retained
              samples; request rate is unavailable.
            </p>
          )}
          <p className="text-sm text-slate-600">
            Observed {data.observation_seconds.toFixed(1)} seconds of this
            worker. Process uptime: {(data.uptime_seconds / 60).toFixed(1)}{" "}
            minutes. Started{" "}
            {new Date(data.process_started_at).toLocaleString()}. Sample
            capacity: {data.sample_capacity.toLocaleString()}.
          </p>
          <CountBars
            title="Recorded HTTP responses"
            items={data.statuses}
            empty="No API responses observed in this window."
          />
          {data.endpoints.length > 0 && (
            <div className="max-h-96 overflow-auto rounded-xl border border-slate-200">
              <table className="w-full min-w-[620px] text-left text-sm">
                <caption className="bg-slate-50 px-3 py-3 text-left font-semibold text-slate-900">
                  Busiest API routes in this worker (up to 50)
                </caption>
                <thead className="sticky top-0 bg-slate-50">
                  <tr>
                    <th className="px-3 py-2">Route template</th>
                    <th className="px-3 py-2">Requests</th>
                    <th className="px-3 py-2">5xx</th>
                    <th className="px-3 py-2">Mean</th>
                    <th className="px-3 py-2">P95</th>
                  </tr>
                </thead>
                <tbody>
                  {data.endpoints.map((row) => (
                    <tr
                      key={`${row.method}:${row.route}`}
                      className="border-t border-slate-100"
                    >
                      <td className="max-w-sm break-words px-3 py-3 font-mono">
                        {row.method} {row.route}
                      </td>
                      <td className="px-3 py-3">{row.requests}</td>
                      <td className="px-3 py-3">{row.server_errors}</td>
                      <td className="whitespace-nowrap px-3 py-3">
                        {milliseconds(row.mean_ms)}
                      </td>
                      <td className="whitespace-nowrap px-3 py-3">
                        {milliseconds(row.p95_ms)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {data.other_endpoint_requests > 0 && (
            <p className="text-sm text-slate-600">
              {data.other_endpoint_requests} requests belong to routes outside
              this table.
            </p>
          )}
          <p className="text-sm text-slate-600">{data.readiness.note}</p>
          <ul className="space-y-1 text-sm leading-relaxed text-slate-600">
            {data.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
          <p className="break-words text-sm text-slate-500">
            Worker {data.worker_id}. Updated{" "}
            {new Date(data.generated_at).toLocaleString()}.
          </p>
        </>
      )}
    </>
  );
}

export function SystemPerformancePanel() {
  const [minutes, setMinutes] = useState(15);
  return (
    <section
      aria-labelledby="system-performance-title"
      className="min-w-0 space-y-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6"
    >
      <div>
        <h2
          id="system-performance-title"
          className="text-lg font-bold text-slate-950"
        >
          System performance monitoring
        </h2>
        <p className="mt-1 text-base text-slate-600">
          Administrator view of this API worker. Patient and date filters do not
          apply.
        </p>
      </div>
      <div className="max-w-xs">
        <label
          htmlFor="performance-window"
          className="mb-1 block text-sm font-semibold text-slate-700"
        >
          Rolling observation window
        </label>
        <select
          id="performance-window"
          value={minutes}
          onChange={(event) => setMinutes(Number(event.target.value))}
          className="min-h-11 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
        >
          {[1, 5, 15, 60].map((value) => (
            <option key={value} value={value}>
              Last {value} minute{value === 1 ? "" : "s"}
            </option>
          ))}
        </select>
      </div>
      <PerformanceWindow key={minutes} minutes={minutes} />
    </section>
  );
}
