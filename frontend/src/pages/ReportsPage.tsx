import { useCallback, useEffect, useRef, useState } from "react";
import { FileText, Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import { AppNavbar } from "../components/AppNavbar";
import { ReportPreview } from "../components/ReportPreview";
import { useAuth } from "../context/AuthContext";
import {
  createDiseaseReport,
  createRiskReport,
  createPatientSummary,
  fetchRiskReportSources,
  fetchReport,
  fetchReports,
} from "../services/reports";
import {
  fetchMySymptomAssessments,
  fetchPatientSymptomAssessments,
} from "../services/symptoms";
import type {
  ReportDetail,
  ReportListItem,
  ReportType,
} from "../types/reports";
import type { SavedRiskAssessmentItem } from "../types/risk";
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
  const [kind, setKind] = useState<ReportType>("disease_prediction");
  const [riskSources, setRiskSources] = useState<SavedRiskAssessmentItem[]>([]);
  const [riskId, setRiskId] = useState("");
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
      setRiskSources([]);
      setRiskId("");
      setPreview(null);
      setError("");
      setLoading(true);
      setBusy(false);
      try {
        const [itemsResult, checksResult, risksResult] =
          await Promise.allSettled([
            fetchReports(id),
            isPatient
              ? fetchMySymptomAssessments()
              : fetchPatientSymptomAssessments(id),
            fetchRiskReportSources(id, isPatient),
          ]);
        if (request !== scope.current) return;
        if (itemsResult.status === "rejected") throw itemsResult.reason;
        const checks =
          checksResult.status === "fulfilled" ? checksResult.value : [];
        const risks =
          risksResult.status === "fulfilled" ? risksResult.value : [];
        setPatientId(id);
        setReports(itemsResult.value);
        setAssessments(checks);
        setAssessmentId(checks[0] ? String(checks[0].assessment_id) : "");
        setRiskSources(risks);
        setRiskId(risks[0] ? String(risks[0].id) : "");
        const failures = [
          checksResult.status === "rejected"
            ? "Saved symptom checks could not be loaded."
            : "",
          risksResult.status === "rejected"
            ? "Risk assessment history could not be loaded."
            : "",
        ].filter(Boolean);
        if (failures.length) setError(failures.join(" "));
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
    const sourceId = kind === "disease_prediction" ? assessmentId : riskId;
    if (patientId === null || busy || (kind !== "patient_summary" && !sourceId))
      return;
    const request = scope.current;
    setBusy(true);
    setError("");
    setPreview(null);
    try {
      const report =
        kind === "disease_prediction"
          ? await createDiseaseReport(Number(sourceId))
          : kind === "risk_assessment"
            ? await createRiskReport(Number(sourceId))
            : await createPatientSummary(patientId);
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

  const sourceOptions =
    kind === "disease_prediction"
      ? assessments.map((item) => ({
          id: String(item.assessment_id),
          label: `#${item.assessment_id} · ${new Date(item.created_at).toLocaleString()} · ${item.validated_symptoms
            .map((symptom) => symptom.name)
            .slice(0, 3)
            .join(", ")}`,
        }))
      : riskSources.map((item) => ({
          id: String(item.id),
          label: `#${item.id} · ${new Date(item.created_at).toLocaleString()} · ${item.status.startsWith("categorized:") ? item.risk_category : "Partial risk record"}`,
        }));
  const sourceValue = kind === "disease_prediction" ? assessmentId : riskId;
  const isSummary = kind === "patient_summary";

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
                  disabled={busy || loading}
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
              <p className="mt-1 text-sm leading-relaxed text-slate-600">
                {kind === "disease_prediction"
                  ? "The prediction is generated now from the saved symptoms. An earlier unsaved prediction may differ."
                  : isSummary
                    ? "Combines the available health history and recent saved records. Sources may come from different checks and are dated separately."
                    : "Uses the saved risk assessment. Older records are marked incomplete when a full assessment was not stored."}
              </p>
              {isSummary || sourceOptions.length ? (
                <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
                  {!isSummary && (
                    <div className="min-w-0 flex-1">
                      <label
                        htmlFor="report-assessment"
                        className="mb-1 block text-sm font-semibold text-slate-700"
                      >
                        {kind === "disease_prediction"
                          ? "Saved symptom check"
                          : "Saved risk assessment"}
                      </label>
                      <select
                        id="report-assessment"
                        value={sourceValue}
                        disabled={busy || loading}
                        onChange={(event) =>
                          kind === "disease_prediction"
                            ? setAssessmentId(event.target.value)
                            : setRiskId(event.target.value)
                        }
                        className="w-full rounded-lg border border-slate-300 px-3 py-2 pr-10 text-base"
                      >
                        {sourceOptions.map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                  <button
                    type="button"
                    disabled={busy || loading || (!isSummary && !sourceValue)}
                    onClick={() => void generate()}
                    className="inline-flex items-center justify-center gap-2 rounded-lg bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
                  >
                    <FileText aria-hidden="true" className="h-4 w-4" />
                    {busy ? "Working…" : "Generate report"}
                  </button>
                </div>
              ) : (
                <p className="mt-3 text-base text-slate-600">
                  {kind === "disease_prediction"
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
            {preview && <ReportPreview report={preview} />}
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
                <ul className="mt-4 max-h-96 divide-y divide-slate-100 overflow-y-auto pr-1">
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
          </>
        )}
      </main>
    </div>
  );
}
