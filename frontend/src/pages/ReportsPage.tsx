import { useCallback, useEffect, useRef, useState } from "react";
import { FileText, Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import { AppNavbar } from "../components/AppNavbar";
import { ReportPreview } from "../components/ReportPreview";
import { useAuth } from "../context/AuthContext";
import {
  createDiseaseReport,
  fetchReport,
  fetchReports,
} from "../services/reports";
import {
  fetchMySymptomAssessments,
  fetchPatientSymptomAssessments,
} from "../services/symptoms";
import type { ReportDetail, ReportListItem } from "../types/reports";
import type { IntegratedSymptomAssessmentResponse } from "../types/symptoms";

export function ReportsPage() {
  const { user } = useAuth();
  const isPatient = user?.role === "patient";
  const [patientInput, setPatientInput] = useState("");
  const [patientId, setPatientId] = useState<number | null>(null);
  const [assessments, setAssessments] = useState<
    IntegratedSymptomAssessmentResponse[]
  >([]);
  const [assessmentId, setAssessmentId] = useState("");
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [preview, setPreview] = useState<ReportDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const scope = useRef(0);

  const loadPatient = useCallback(
    async (id: number) => {
      const request = ++scope.current;
      setPatientId(null);
      setReports([]);
      setAssessments([]);
      setAssessmentId("");
      setPreview(null);
      setError("");
      setLoading(true);
      setBusy(false);
      try {
        const [items, checks] = await Promise.all([
          fetchReports(id),
          isPatient
            ? fetchMySymptomAssessments()
            : fetchPatientSymptomAssessments(id),
        ]);
        if (request !== scope.current) return;
        setPatientId(id);
        setReports(items);
        setAssessments(checks);
        setAssessmentId(checks[0] ? String(checks[0].assessment_id) : "");
      } catch (reason) {
        if (request === scope.current)
          setError(
            reason instanceof Error
              ? reason.message
              : "Unable to load reports.",
          );
      } finally {
        if (request === scope.current) setLoading(false);
      }
    },
    [isPatient],
  );

  useEffect(() => {
    if (user && isPatient) void loadPatient(user.id);
    return () => {
      scope.current += 1;
    };
  }, [user?.id, isPatient, loadPatient]);

  async function generate() {
    if (!assessmentId || busy) return;
    const request = scope.current;
    setBusy(true);
    setError("");
    try {
      const report = await createDiseaseReport(Number(assessmentId));
      if (request !== scope.current) return;
      setPreview(report);
      setReports((items) => [report, ...items].slice(0, 50));
    } catch (reason) {
      if (request === scope.current)
        setError(
          reason instanceof Error
            ? reason.message
            : "Unable to generate the report.",
        );
    } finally {
      if (request === scope.current) setBusy(false);
    }
  }

  async function openReport(id: string) {
    const request = scope.current;
    setBusy(true);
    setError("");
    setPreview(null);
    try {
      const report = await fetchReport(id);
      if (request === scope.current) setPreview(report);
    } catch (reason) {
      if (request === scope.current)
        setError(
          reason instanceof Error
            ? reason.message
            : "Unable to open this report.",
        );
    } finally {
      if (request === scope.current) setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <AppNavbar />
      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <header>
          <h1 className="text-2xl font-bold text-slate-950 sm:text-3xl">
            Health reports
          </h1>
          <p className="mt-2 max-w-2xl text-base text-slate-600">
            Create a saved report from a symptom check. Reports preserve the
            information recorded when they are generated.
          </p>
        </header>
        {!isPatient && (
          <form
            onSubmit={(event) => {
              event.preventDefault();
              const id = Number(patientInput);
              if (!Number.isSafeInteger(id) || id < 1) {
                setError("Enter a valid patient ID.");
                return;
              }
              void loadPatient(id);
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
              disabled={loading || busy}
              className="rounded-lg bg-teal-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
            >
              Load patient reports
            </button>
          </form>
        )}
        {error && (
          <div
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-base text-rose-900"
          >
            {error}
          </div>
        )}
        {loading && (
          <p
            role="status"
            className="flex items-center gap-2 text-base text-slate-600"
          >
            <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" />
            Loading reports…
          </p>
        )}
        {patientId !== null && (
          <>
            <section
              aria-label="Generate report"
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5"
            >
              <h2 className="text-lg font-semibold text-slate-950">
                Create a disease prediction report
              </h2>
              <p className="mt-1 text-sm leading-relaxed text-slate-600">
                The prediction is generated now from the saved symptoms. An
                earlier unsaved prediction may differ.
              </p>
              {assessments.length ? (
                <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
                  <div className="min-w-0 flex-1">
                    <label
                      htmlFor="report-assessment"
                      className="mb-1 block text-sm font-semibold text-slate-700"
                    >
                      Saved symptom check
                    </label>
                    <select
                      id="report-assessment"
                      value={assessmentId}
                      onChange={(event) => setAssessmentId(event.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 text-base"
                    >
                      {assessments.map((item) => (
                        <option
                          key={item.assessment_id}
                          value={item.assessment_id}
                        >
                          #{item.assessment_id} ·{" "}
                          {new Date(item.created_at).toLocaleString()} ·{" "}
                          {item.validated_symptoms
                            .map((symptom) => symptom.name)
                            .slice(0, 3)
                            .join(", ")}
                        </option>
                      ))}
                    </select>
                  </div>
                  <button
                    type="button"
                    disabled={busy || loading || !assessmentId}
                    onClick={() => void generate()}
                    className="inline-flex items-center justify-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
                  >
                    <FileText aria-hidden="true" className="h-4 w-4" />
                    {busy ? "Working…" : "Generate report"}
                  </button>
                </div>
              ) : (
                <p className="mt-3 text-base text-slate-600">
                  No saved symptom checks are available.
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
            <section
              aria-labelledby="saved-reports-title"
              className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5"
            >
              <h2
                id="saved-reports-title"
                className="text-lg font-semibold text-slate-950"
              >
                Saved reports · Patient #{patientId}
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                Showing up to 50 reports, newest first.
              </p>
              {reports.length ? (
                <ul className="mt-4 divide-y divide-slate-100">
                  {reports.map((item) => (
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
                        disabled={busy || loading}
                        onClick={() => void openReport(item.id)}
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
            </section>
            {preview && <ReportPreview report={preview} />}
          </>
        )}
      </main>
    </div>
  );
}
