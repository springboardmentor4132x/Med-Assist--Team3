import { useEffect, useState } from "react";
import { FileText, Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import { AppNavbar } from "../components/AppNavbar";
import { ReportPreview } from "../components/ReportPreview";
import { useAuth } from "../context/AuthContext";
import { sourceLabels, useReportWorkspace } from "../hooks/useReportWorkspace";
import type { ReportSourceKind, ReportType } from "../types/reports";

const sourceKinds: ReportSourceKind[] = [
  "symptom_assessment",
  "risk_assessment",
];

export function ReportsPage() {
  const { user } = useAuth();
  const workspace = useReportWorkspace(user);
  const isPatient = user?.role === "patient";
  const [patientInput, setPatientInput] = useState("");
  const [kind, setKind] = useState<ReportType>("disease_prediction");
  useEffect(() => {
    setPatientInput("");
  }, [user?.id, user?.role]);
  const isSummary = kind === "patient_summary";
  const sourceKind: ReportSourceKind =
    kind === "disease_prediction" ? "symptom_assessment" : "risk_assessment";
  const source = workspace.sources[sourceKind];
  const disabled = workspace.loading || workspace.busy;

  return (
    <div className="min-h-screen bg-slate-50">
      <AppNavbar />
      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <header>
          <h1 className="text-2xl font-bold text-slate-950 sm:text-3xl">
            Health reports
          </h1>
          <p className="mt-2 max-w-2xl text-base text-slate-600">
            Create a report from saved assessment records. Reports preserve the
            information recorded when they are generated.
          </p>
        </header>
        {!isPatient && (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              const id = Number(patientInput);
              if (!Number.isSafeInteger(id) || id < 1) {
                workspace.setError("Enter a valid patient ID.");
                return;
              }
              void workspace.loadPatient(id);
            }}
            className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-4"
          >
            <div className="min-w-0 flex-1">
              <label
                htmlFor="report-patient-id"
                className="mb-1 block text-sm font-semibold text-slate-700"
              >
                Patient ID
              </label>
              <input
                id="report-patient-id"
                type="number"
                min="1"
                required
                value={patientInput}
                onChange={(event) => setPatientInput(event.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-base"
              />
            </div>
            <button
              disabled={disabled}
              className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
            >
              Load patient reports
            </button>
          </form>
        )}
        {workspace.error && (
          <div
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-base text-rose-900"
          >
            {workspace.error}
          </div>
        )}
        {workspace.loading && (
          <p
            role="status"
            className="flex items-center gap-2 text-base text-slate-600"
          >
            <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" />
            Loading reports...
          </p>
        )}
        {workspace.patientId !== null && (
          <>
            {sourceKinds.map(
              (item) =>
                workspace.sources[item].error && (
                  <div
                    key={item}
                    role="alert"
                    className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-base text-amber-950"
                  >
                    <p>{workspace.sources[item].error}</p>
                    <button
                      type="button"
                      disabled={disabled || workspace.sources[item].loading}
                      onClick={() => void workspace.loadSources(item)}
                      className="mt-2 rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm font-semibold disabled:opacity-50"
                    >
                      Retry {sourceLabels[item].toLowerCase()}
                    </button>
                  </div>
                ),
            )}
            <section
              aria-label="Generate report"
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5"
            >
              <h2 className="text-lg font-semibold text-slate-950">
                Create a health report
              </h2>
              <div className="mt-3 max-w-md">
                <label
                  htmlFor="report-kind"
                  className="mb-1 block text-sm font-semibold text-slate-700"
                >
                  Report type
                </label>
                <select
                  id="report-kind"
                  disabled={disabled}
                  value={kind}
                  onChange={(event) =>
                    setKind(event.target.value as ReportType)
                  }
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 text-base"
                >
                  <option value="disease_prediction">
                    Disease prediction report
                  </option>
                  <option value="risk_assessment">
                    Risk assessment report
                  </option>
                  <option value="patient_summary">
                    Patient health summary
                  </option>
                </select>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">
                {kind === "disease_prediction"
                  ? "The prediction is generated now from the saved symptoms. An earlier unsaved prediction may differ."
                  : isSummary
                    ? "Combines the available health history and recent saved records. Sources may come from different checks and are dated separately."
                    : "Uses the saved risk assessment. Older records are marked incomplete when a full assessment was not stored."}
              </p>
              {isSummary || source.items.length > 0 ? (
                <>
                  <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
                    {!isSummary && (
                      <div className="min-w-0 flex-1">
                        <label
                          htmlFor="report-assessment"
                          className="mb-1 block text-sm font-semibold text-slate-700"
                        >
                          {sourceKind === "symptom_assessment"
                            ? "Saved symptom check"
                            : "Saved risk assessment"}
                        </label>
                        <select
                          id="report-assessment"
                          disabled={disabled}
                          value={source.selectedId}
                          onChange={(event) =>
                            workspace.selectSource(
                              sourceKind,
                              event.target.value,
                            )
                          }
                          className="w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 text-base"
                        >
                          {source.items.map((item) => (
                            <option key={item.id} value={item.id}>
                              #{item.id} -{" "}
                              {new Date(item.recorded_at).toLocaleString()} -{" "}
                              {item.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    )}
                    <button
                      type="button"
                      disabled={disabled || (!isSummary && !source.selectedId)}
                      onClick={() => void workspace.generate(kind)}
                      className="inline-flex items-center justify-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
                    >
                      <FileText aria-hidden="true" className="h-4 w-4" />
                      {workspace.busy ? "Working..." : "Generate report"}
                    </button>
                  </div>
                  {!isSummary && source.hasMore && !source.error && (
                    <button
                      type="button"
                      disabled={disabled || source.loading}
                      onClick={() => void workspace.loadSources(sourceKind)}
                      className="mt-3 rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50"
                    >
                      {source.loading
                        ? "Loading older records..."
                        : `Load older ${sourceKind === "symptom_assessment" ? "symptom checks" : "risk assessments"}`}
                    </button>
                  )}
                </>
              ) : source.loading ? (
                <p role="status" className="mt-3 text-base text-slate-600">
                  Loading saved records...
                </p>
              ) : source.error ? (
                <p className="mt-3 text-base text-slate-600">
                  Source records are unavailable. Retry loading them to create
                  this report.
                </p>
              ) : (
                <p className="mt-3 text-base text-slate-600">
                  {sourceKind === "symptom_assessment"
                    ? "No saved symptom checks are available."
                    : "No saved risk assessments are available."}
                  {isPatient && (
                    <>
                      {" "}
                      <Link
                        to="/symptoms"
                        className="font-semibold text-teal-700 underline"
                      >
                        Check your symptoms
                      </Link>{" "}
                      to create one.
                    </>
                  )}
                </p>
              )}
            </section>
            {workspace.preview && <ReportPreview report={workspace.preview} />}
            <section
              aria-labelledby="saved-reports-title"
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5"
            >
              <h2
                id="saved-reports-title"
                className="text-lg font-semibold text-slate-950"
              >
                Saved reports for patient #{workspace.patientId}
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                {workspace.reports.length} reports loaded, newest first.
              </p>
              {workspace.reports.length > 0 ? (
                <ul className="mt-4 max-h-96 divide-y divide-slate-100 overflow-y-auto pr-1">
                  {workspace.reports.map((item) => (
                    <li
                      key={item.id}
                      className="flex flex-wrap items-center justify-between gap-3 py-3"
                    >
                      <div className="min-w-0">
                        <p className="text-base font-semibold text-slate-900">
                          {item.title}
                        </p>
                        <p className="mt-1 text-sm text-slate-600">
                          {new Date(item.created_at).toLocaleString()}
                        </p>
                      </div>
                      <button
                        type="button"
                        disabled={disabled}
                        onClick={() => void workspace.openReport(item.id)}
                        aria-label={`Open ${item.title} from ${new Date(item.created_at).toLocaleString()}`}
                        className="rounded-lg border border-slate-200 px-4 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50"
                      >
                        Open report
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-4 rounded-lg bg-slate-50 p-4 text-base text-slate-600">
                  No reports yet. Generate a report to keep a saved copy.
                </p>
              )}
              {workspace.reportsError && (
                <p role="alert" className="mt-3 text-base text-rose-800">
                  {workspace.reportsError}
                </p>
              )}
              {(workspace.hasMoreReports || workspace.reportsError) && (
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => void workspace.loadOlderReports()}
                  className="mt-3 rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50"
                >
                  {workspace.busy
                    ? "Working..."
                    : workspace.reportsError
                      ? "Retry loading older reports"
                      : "Load older reports"}
                </button>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
