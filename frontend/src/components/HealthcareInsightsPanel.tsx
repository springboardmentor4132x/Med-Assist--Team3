import { useAnalyticsResource } from "../hooks/useAnalyticsResource";
import { fetchHealthcareInsights } from "../services/analytics";
import type { AnalyticsFilters } from "../types/analytics";
import { CountBars, DailyChart, Stat } from "./AnalyticsCharts";
import { AnalyticsPanelState } from "./DiseaseAnalyticsPanel";

export function HealthcareInsightsPanel({
  filters,
  revision,
}: {
  filters: AnalyticsFilters;
  revision: number;
}) {
  const resource = useAnalyticsResource(
    filters,
    revision,
    fetchHealthcareInsights,
  );
  const data = resource.data,
    reference = data?.population_reference;
  return (
    <section
      aria-labelledby="healthcare-insights-title"
      className="min-w-0 space-y-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6"
    >
      <div>
        <h2
          id="healthcare-insights-title"
          className="text-lg font-bold text-slate-950"
        >
          Healthcare insights
        </h2>
        <p className="mt-1 text-base text-slate-600">
          Saved risk assessments and care guidance, with population context
          shown separately.
        </p>
      </div>
      <AnalyticsPanelState {...resource} />
      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Saved risk records" value={data.risk_records} />
            <Stat
              label="Categorized assessments"
              value={data.categorized_records}
            />
            <Stat label="Saved care plans" value={data.care_plans} />
            <Stat
              label="Historical emergency flags"
              value={data.emergency_flags}
            />
          </div>
          <p className="rounded-xl bg-slate-50 p-4 text-sm leading-relaxed text-slate-700">
            Risk record quality: {data.full_risk_snapshots} full snapshots;{" "}
            {data.legacy_risk_records} legacy records, including{" "}
            {data.uncategorized_risk_records} without a recorded category;{" "}
            {data.invalid_risk_records} invalid snapshots excluded. Emergency
            counts use full snapshots only.
          </p>
          <div className="grid min-w-0 gap-6 lg:grid-cols-2">
            <CountBars
              title="Recorded risk categories"
              items={data.risk_categories}
              empty="No categorized risk assessments in this period."
            />
            <CountBars
              title="Recommended specialties in saved plans"
              items={data.specialists}
              empty="No saved care plans in this period."
            />
            <DailyChart
              title="Saved care plans per day"
              points={data.daily_care_plans}
            />
          </div>
          <ul className="space-y-1 text-sm leading-relaxed text-slate-600">
            {data.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
          {data.population_reference_error && (
            <p
              role="alert"
              className="rounded-lg bg-amber-50 p-3 text-base text-amber-950"
            >
              {data.population_reference_error}
            </p>
          )}
          {reference && (
            <section
              aria-label="Separate population reference"
              className="space-y-4 rounded-xl border border-cyan-200 bg-cyan-50/40 p-4"
            >
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  Population reference: CDC BRFSS {reference.year}
                </h3>
                <p className="mt-1 text-sm text-slate-700">
                  {reference.geography}. {reference.population}.
                </p>
                <p className="mt-1 text-sm font-semibold text-slate-700">
                  {reference.statistic}.
                </p>
                <p className="mt-1 text-sm text-slate-600">
                  {reference.use}. This reference is independent of the selected
                  activity period.
                </p>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {reference.indicators.map((item) => (
                  <article
                    key={item.id}
                    className="min-w-0 rounded-lg border border-cyan-100 bg-white p-4"
                  >
                    <h4 className="text-base font-semibold text-slate-900">
                      {item.topic}
                    </h4>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">
                      {item.question}
                    </p>
                    <p className="mt-3 text-lg font-bold text-slate-950">
                      {item.percent.toFixed(1)}%{" "}
                      <span className="text-sm font-normal text-slate-700">
                        response: {item.response}
                      </span>
                    </p>
                    <p className="mt-1 text-sm text-slate-600">
                      {item.states_in_summary} states/territories in summary.{" "}
                      {item.source_footnote}
                    </p>
                  </article>
                ))}
              </div>
              <p className="text-sm text-slate-600">
                <a
                  href={reference.source_url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-semibold text-teal-800 underline"
                >
                  CDC BRFSS source
                </a>{" "}
                | Retrieved{" "}
                {new Date(reference.retrieved_at).toLocaleDateString()} |{" "}
                <a
                  href={reference.license_url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-teal-800 underline"
                >
                  {reference.license}
                </a>
              </p>
            </section>
          )}
          <p className="text-sm text-slate-500">
            Updated {new Date(data.generated_at).toLocaleString()}
          </p>
        </>
      )}
    </section>
  );
}
