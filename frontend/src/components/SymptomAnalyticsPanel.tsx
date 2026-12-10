import { useAnalyticsResource } from "../hooks/useAnalyticsResource";
import { fetchSymptomAnalytics } from "../services/analytics";
import type { AnalyticsFilters } from "../types/analytics";
import { CountBars, DailyChart, Stat } from "./AnalyticsCharts";
import { AnalyticsPanelState } from "./DiseaseAnalyticsPanel";

export function SymptomAnalyticsPanel({
  filters,
  revision,
}: {
  filters: AnalyticsFilters;
  revision: number;
}) {
  const resource = useAnalyticsResource(
    filters,
    revision,
    fetchSymptomAnalytics,
  );
  const data = resource.data;
  return (
    <section
      aria-labelledby="symptom-analytics-title"
      className="min-w-0 space-y-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6"
    >
      <div>
        <h2
          id="symptom-analytics-title"
          className="text-lg font-bold text-slate-950"
        >
          Symptom trend analysis
        </h2>
        <p className="mt-1 text-base text-slate-600">
          Frequency and recorded severity of symptoms in saved checks.
        </p>
      </div>
      <AnalyticsPanelState {...resource} />
      {data && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat label="Saved symptom checks" value={data.saved_checks} />
            <Stat label="Valid checks" value={data.valid_checks} />
            <Stat label="Distinct symptoms" value={data.symptoms.length} />
            <Stat label="Symptom mentions" value={data.symptom_mentions} />
          </div>
          {data.invalid_checks > 0 && (
            <p
              role="alert"
              className="rounded-lg bg-amber-50 p-3 text-base text-amber-950"
            >
              {data.invalid_checks} incomplete checks were excluded from trends.
            </p>
          )}
          <div className="grid min-w-0 gap-6 lg:grid-cols-2">
            <CountBars
              title="Most recorded symptoms"
              items={data.symptoms}
              empty="No valid saved symptom checks in this period."
            />
            <DailyChart
              title="Valid symptom checks per day"
              points={data.daily}
            />
            <CountBars
              title="Recorded symptom severity"
              items={data.severities}
              empty="No symptom severity records in this period."
            />
            <CountBars
              title="Symptom categories"
              items={data.categories}
              empty="No symptom category records in this period."
            />
          </div>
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
