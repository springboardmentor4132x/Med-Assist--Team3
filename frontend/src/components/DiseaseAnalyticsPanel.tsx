import { Link } from "react-router-dom";
import { useAnalyticsResource } from "../hooks/useAnalyticsResource";
import { fetchDiseaseAnalytics } from "../services/analytics";
import type { AnalyticsFilters } from "../types/analytics";
import { CountBars, DailyChart, Stat } from "./AnalyticsCharts";

export function AnalyticsPanelState({
  loading,
  error,
  retry,
}: {
  loading: boolean;
  error: string;
  retry: () => void;
}) {
  return loading ? (
    <p role="status" className="py-4 text-base text-slate-600">
      Loading analytics...
    </p>
  ) : error ? (
    <div
      role="alert"
      className="mt-3 rounded-xl bg-amber-50 p-4 text-base text-amber-950"
    >
      <p>{error}</p>
      <button
        type="button"
        onClick={retry}
        className="mt-2 min-h-11 rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm font-semibold"
      >
        Retry this section
      </button>
    </div>
  ) : null;
}

export function DiseaseAnalyticsPanel({
  filters,
  revision,
}: {
  filters: AnalyticsFilters;
  revision: number;
}) {
  const resource = useAnalyticsResource(
    filters,
    revision,
    fetchDiseaseAnalytics,
  );
  const data = resource.data;
  return (
    <section
      aria-labelledby="disease-analytics-title"
      className="min-w-0 space-y-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6"
    >
      <div>
        <h2
          id="disease-analytics-title"
          className="text-lg font-bold text-slate-950"
        >
          Disease prediction analytics
        </h2>
        <p className="mt-1 text-base text-slate-600">
          Patterns in saved prediction reports, with repeated reports kept
          separate.
        </p>
      </div>
      <AnalyticsPanelState {...resource} />
      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Saved reports" value={data.saved_reports} />
            <Stat
              label="Distinct symptom checks"
              value={data.distinct_checks}
            />
            <Stat label="Repeated reports" value={data.repeated_reports} />
            <Stat
              label="Possible conditions recorded"
              value={data.conditions.length}
            />
          </div>
          {data.invalid_reports > 0 && (
            <p
              role="alert"
              className="rounded-lg bg-amber-50 p-3 text-base text-amber-950"
            >
              {data.invalid_reports} incomplete reports were excluded from
              condition counts.
            </p>
          )}
          <div className="grid min-w-0 gap-6 lg:grid-cols-2">
            <CountBars
              title="Recorded possible conditions"
              items={data.conditions}
              empty="No valid saved prediction reports in this period."
            />
            <DailyChart
              title="Distinct checks represented each day"
              points={data.daily}
            />
          </div>
          {data.saved_reports === 0 && (
            <p className="text-base text-slate-600">
              Generate a{" "}
              <Link
                to="/reports"
                className="font-semibold text-teal-800 underline"
              >
                disease prediction report
              </Link>{" "}
              from a saved symptom check to include it here.
            </p>
          )}
          <ul className="space-y-1 text-sm leading-relaxed text-slate-600">
            {data.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
          <p className="text-sm text-slate-500">
            Updated {new Date(data.generated_at).toLocaleString()}
          </p>
        </>
      )}
    </section>
  );
}
