import { useState } from "react";
import { AppNavbar } from "../components/AppNavbar";
import { DiseaseAnalyticsPanel } from "../components/DiseaseAnalyticsPanel";
import { SymptomAnalyticsPanel } from "../components/SymptomAnalyticsPanel";
import { HealthcareInsightsPanel } from "../components/HealthcareInsightsPanel";
import { SystemPerformancePanel } from "../components/SystemPerformancePanel";
import { useAuth } from "../context/AuthContext";
import type { AnalyticsFilters } from "../types/analytics";

function initialFilters(role: string, userId: number): AnalyticsFilters {
  const end = new Date();
  const start = new Date(end);
  start.setUTCDate(start.getUTCDate() - 29);
  return {
    start_date: start.toISOString().slice(0, 10),
    end_date: end.toISOString().slice(0, 10),
    scope: role === "admin" ? "platform" : "patient",
    ...(role === "patient" ? { patient_id: userId } : {}),
  };
}

function AnalyticsWorkspace({
  userId,
  role,
}: {
  userId: number;
  role: string;
}) {
  const [draft, setDraft] = useState(() => initialFilters(role, userId));
  const [patientInput, setPatientInput] = useState("");
  const [filters, setFilters] = useState<AnalyticsFilters | null>(() =>
    role === "patient" || role === "admin"
      ? initialFilters(role, userId)
      : null,
  );
  const [revision, setRevision] = useState(0);
  const [error, setError] = useState("");
  const [activeSection, setActiveSection] = useState("disease");
  function apply(event: React.FormEvent) {
    event.preventDefault();
    const start = Date.parse(draft.start_date + "T00:00:00Z"),
      end = Date.parse(draft.end_date + "T00:00:00Z");
    if (
      !Number.isFinite(start) ||
      !Number.isFinite(end) ||
      end < start ||
      (end - start) / 86400000 > 365
    ) {
      setError("Choose an ordered date range of at most 366 days.");
      return;
    }
    const patientId = role === "patient" ? userId : Number(patientInput);
    if (
      draft.scope === "patient" &&
      (!Number.isSafeInteger(patientId) || patientId < 1)
    ) {
      setError("Enter a valid patient ID.");
      return;
    }
    setError("");
    setFilters({
      ...draft,
      patient_id: draft.scope === "patient" ? patientId : undefined,
    });
    setRevision((old) => old + 1);
  }
  return (
    <div className="min-h-screen bg-slate-50">
      <AppNavbar />
      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <header>
          <h1 className="text-2xl font-bold text-slate-950 sm:text-3xl">
            Health analytics
          </h1>
          <p className="mt-2 max-w-3xl text-base text-slate-600">
            Explore saved assessment activity over time. Counts describe
            recorded activity and do not establish a diagnosis or population
            disease rates.
          </p>
        </header>
        <nav aria-label="Analytics sections" className="flex flex-wrap gap-2">
          {[
            ["disease", "Disease predictions"],
            ["symptoms", "Symptom trends"],
            ["healthcare", "Healthcare insights"],
            ...(role === "admin" ? [["system", "System performance"]] : []),
          ].map(([value, label]) => (
            <button
              key={value}
              type="button"
              aria-pressed={activeSection === value}
              onClick={() => setActiveSection(value)}
              className={`min-h-11 rounded-xl border px-4 py-2 text-sm font-semibold ${activeSection === value ? "border-teal-700 bg-teal-700 text-white" : "border-slate-200 bg-white text-slate-700 hover:bg-slate-100"}`}
            >
              {label}
            </button>
          ))}
        </nav>
        {activeSection !== "system" && (
          <>
            <form
              onSubmit={apply}
              className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-4"
            >
              <div className="w-full min-w-0 sm:flex-1">
                <label
                  htmlFor="analytics-start"
                  className="mb-1 block text-sm font-semibold text-slate-700"
                >
                  Start date (UTC)
                </label>
                <input
                  id="analytics-start"
                  type="date"
                  required
                  value={draft.start_date}
                  onChange={(event) =>
                    setDraft((old) => ({
                      ...old,
                      start_date: event.target.value,
                    }))
                  }
                  className="min-h-11 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
                />
              </div>
              <div className="w-full min-w-0 sm:flex-1">
                <label
                  htmlFor="analytics-end"
                  className="mb-1 block text-sm font-semibold text-slate-700"
                >
                  End date (UTC)
                </label>
                <input
                  id="analytics-end"
                  type="date"
                  required
                  value={draft.end_date}
                  onChange={(event) =>
                    setDraft((old) => ({
                      ...old,
                      end_date: event.target.value,
                    }))
                  }
                  className="min-h-11 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
                />
              </div>
              {role === "admin" && (
                <div className="w-full min-w-0 sm:flex-1">
                  <label
                    htmlFor="analytics-scope"
                    className="mb-1 block text-sm font-semibold text-slate-700"
                  >
                    View
                  </label>
                  <select
                    id="analytics-scope"
                    value={draft.scope}
                    onChange={(event) =>
                      setDraft((old) => ({
                        ...old,
                        scope: event.target.value as AnalyticsFilters["scope"],
                      }))
                    }
                    className="min-h-11 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
                  >
                    <option value="platform">Platform activity</option>
                    <option value="patient">Patient activity</option>
                  </select>
                </div>
              )}
              {role !== "patient" && draft.scope === "patient" && (
                <div className="w-full min-w-0 sm:flex-1">
                  <label
                    htmlFor="analytics-patient"
                    className="mb-1 block text-sm font-semibold text-slate-700"
                  >
                    Patient ID
                  </label>
                  <input
                    id="analytics-patient"
                    type="number"
                    min="1"
                    required
                    value={patientInput}
                    onChange={(event) => setPatientInput(event.target.value)}
                    className="min-h-11 w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
                  />
                </div>
              )}
              <button
                type="submit"
                className="min-h-11 rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white"
              >
                Apply filters
              </button>
            </form>
            {error && (
              <p
                role="alert"
                className="rounded-xl bg-amber-50 p-4 text-base text-amber-950"
              >
                {error}
              </p>
            )}
            {filters ? (
              <>
                <p className="text-sm font-medium text-slate-600">
                  {filters.scope === "platform"
                    ? "Platform activity"
                    : `Patient #${filters.patient_id}`}{" "}
                  | {filters.start_date} to {filters.end_date}, inclusive UTC
                  dates
                </p>
                {activeSection === "disease" && (
                  <DiseaseAnalyticsPanel
                    key={JSON.stringify(filters)}
                    filters={filters}
                    revision={revision}
                  />
                )}
                {activeSection === "symptoms" && (
                  <SymptomAnalyticsPanel
                    key={`symptoms:${JSON.stringify(filters)}`}
                    filters={filters}
                    revision={revision}
                  />
                )}
                {activeSection === "healthcare" && (
                  <HealthcareInsightsPanel
                    key={`healthcare:${JSON.stringify(filters)}`}
                    filters={filters}
                    revision={revision}
                  />
                )}
              </>
            ) : (
              <p className="rounded-xl border border-slate-200 bg-white p-5 text-base text-slate-600">
                Enter a patient ID to load authorized patient analytics.
              </p>
            )}
          </>
        )}
        {role === "admin" && activeSection === "system" && (
          <SystemPerformancePanel />
        )}
      </main>
    </div>
  );
}

export function AnalyticsPage() {
  const { user } = useAuth();
  return user ? (
    <AnalyticsWorkspace
      key={`${user.id}:${user.role}`}
      userId={user.id}
      role={user.role}
    />
  ) : null;
}
