import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  AlertTriangle,

  ClipboardList,
  Droplet,
  FileHeart,
  Pill,
  Scissors,
  Search,
  Users,
} from "lucide-react";
import { AppNavbar } from "../components/AppNavbar";
import { ApiError } from "../services/api";
import { getPatientMedicalHistoryRequest } from "../services/medicalHistory";
import { fetchPatientSymptomAssessments } from "../services/symptoms";
import type { MedicalHistory } from "../types/medicalHistory";
import type { IntegratedSymptomAssessmentResponse } from "../types/symptoms";

export function PatientMedicalHistoryViewPage() {
  const [searchParams] = useSearchParams();
  const [patientIdInput, setPatientIdInput] = useState(searchParams.get("patient_id") || "");
  const [history, setHistory] = useState<MedicalHistory | null>(null);
  const [assessments, setAssessments] = useState<
    IntegratedSymptomAssessmentResponse[]
  >([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    const parsedId = Number(patientIdInput.trim());

    if (!parsedId || parsedId <= 0) {
      setError("Please enter a valid numeric Patient ID.");
      return;
    }

    setLoading(true);
    setError(null);
    setHistory(null);
    setAssessments([]);

    try {
      const [historyData, assessmentData] = await Promise.all([
        getPatientMedicalHistoryRequest(parsedId),
        fetchPatientSymptomAssessments(parsedId),
      ]);
      setHistory(historyData);
      setAssessments(assessmentData);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to retrieve patient medical history."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <AppNavbar />

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Patient Medical History &amp; Assessments (Read-Only)
          </h2>
          <p className="mt-1 text-base text-slate-500">
            Enter a Patient ID to review their baseline conditions, allergies, medications, lifestyle risks, and integrated symptom assessments.
          </p>
          <Link to="/patient-access" className="mt-2 inline-flex min-h-11 items-center text-sm font-semibold text-teal-700 underline underline-offset-4">View access permissions and shared patients</Link>
        </div>

        {/* Search Bar */}
        <form
          onSubmit={handleSearch}
          className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
        >
          <input
            type="number"
            min={1}
            value={patientIdInput}
            onChange={(e) => setPatientIdInput(e.target.value)}
            placeholder="Enter Patient User ID (e.g., 1)"
            aria-label="Patient user ID"
            className="w-full min-w-0 flex-auto rounded-xl border border-slate-300 px-4 py-2.5 text-base text-slate-900 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-100 sm:w-auto sm:flex-1"
          />
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
          >
            <Search className="h-4 w-4" />
            {loading ? "Searching..." : "View Record"}
          </button>
        </form>

        {error && (
          <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-base text-rose-800">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            {error}
          </div>
        )}

        {!history && !loading && !error && (
          <div className="rounded-2xl border border-dashed border-slate-200 bg-white px-6 py-12 text-center shadow-xs">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-teal-50 text-teal-700">
              <ClipboardList className="h-6 w-6" />
            </div>
            <h3 className="mt-4 text-base font-bold text-slate-900">
              Ready to Look Up a Patient Record
            </h3>
            <p className="mx-auto mt-1.5 max-w-md text-base leading-relaxed text-slate-500">
              Enter the ID of a patient who has granted you access. Doctor and Clinic accounts also require administrator approval.
            </p>
          </div>
        )}

        {history && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-base text-teal-900">
              <span>
                Showing medical history for <strong>Patient #{history.user_id}</strong>
              </span>
              <span>
                Last updated: {new Date(history.updated_at).toLocaleString()}
              </span>
            </div>

            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
                  <Droplet className="h-4 w-4 text-teal-700" />
                  Blood Group
                </div>
                <p className="mt-3 text-lg font-bold text-slate-900">
                  {history.blood_group || "Not specified"}
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
                  <Activity className="h-4 w-4 text-teal-700" />
                  Lifestyle Indicators
                </div>
                <ul className="mt-3 space-y-1.5 text-base text-slate-700">
                  <li>
                    <span className="font-semibold text-slate-900">Smoking:</span>{" "}
                    <span className="capitalize">
                      {history.lifestyle_factors?.smoking_status || "Not set"}
                    </span>
                  </li>
                  <li>
                    <span className="font-semibold text-slate-900">Alcohol:</span>{" "}
                    <span className="capitalize">
                      {history.lifestyle_factors?.alcohol_consumption || "Not set"}
                    </span>
                  </li>
                  <li>
                    <span className="font-semibold text-slate-900">Activity:</span>{" "}
                    <span className="capitalize">
                      {history.lifestyle_factors?.physical_activity || "Not set"}
                    </span>
                  </li>
                </ul>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
                  <FileHeart className="h-4 w-4 text-teal-700" />
                  Chronic Conditions
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {history.chronic_conditions.length > 0 ? (
                    history.chronic_conditions.map((item) => (
                      <span
                        key={item}
                        className="rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-sm font-semibold text-teal-800"
                      >
                        {item}
                      </span>
                    ))
                  ) : (
                    <span className="text-base text-slate-500">None recorded</span>
                  )}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
                  <AlertTriangle className="h-4 w-4 text-amber-600" />
                  Allergies
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {history.allergies.length > 0 ? (
                    history.allergies.map((item) => (
                      <span
                        key={item}
                        className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-sm font-semibold text-amber-800"
                      >
                        {item}
                      </span>
                    ))
                  ) : (
                    <span className="text-base text-slate-500">None recorded</span>
                  )}
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm md:col-span-2">
                <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
                  <Pill className="h-4 w-4 text-teal-700" />
                  Current Medications
                </div>
                {history.current_medications.length > 0 ? (
                  <ul className="mt-3 divide-y divide-slate-100 text-base">
                    {history.current_medications.map((med, idx) => (
                      <li key={idx} className="flex flex-col gap-1 py-2.5 sm:flex-row sm:justify-between sm:gap-3">
                        <span className="font-semibold text-slate-900">
                          {med.name}
                        </span>
                        <span className="text-slate-500">
                          {[med.dosage, med.frequency]
                            .filter(Boolean)
                            .join(" • ") || "Dosage not specified"}
                        </span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-3 text-base text-slate-500">
                    No active medications recorded
                  </p>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
                  <Scissors className="h-4 w-4 text-teal-700" />
                  Past Surgeries
                </div>
                {history.past_surgeries.length > 0 ? (
                  <ul className="mt-3 space-y-1.5 text-base text-slate-700">
                    {history.past_surgeries.map((s, idx) => (
                      <li key={idx}>
                        <span className="font-medium text-slate-900">
                          {s.procedure}
                        </span>{" "}
                        {s.year ? `(${s.year})` : ""}
                        {s.notes ? ` — ${s.notes}` : ""}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-3 text-base text-slate-500">None recorded</p>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                <div className="flex items-center gap-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
                  <Users className="h-4 w-4 text-teal-700" />
                  Family Medical History
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  {history.family_history.length > 0 ? (
                    history.family_history.map((item) => (
                      <span
                        key={item}
                        className="rounded-full border border-slate-200 bg-slate-100 px-3 py-1 text-sm font-semibold text-slate-700"
                      >
                        {item}
                      </span>
                    ))
                  ) : (
                    <span className="text-base text-slate-500">None recorded</span>
                  )}
                </div>
              </div>
            </div>

            {/* Integrated Symptom Assessments History */}
            <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex min-w-0 items-start gap-2">
                  <ClipboardList className="mt-0.5 h-5 w-5 shrink-0 text-teal-700" />
                  <h3 className="min-w-0 text-base font-bold text-slate-900">
                    Integrated Symptom Assessments ({assessments.length})
                  </h3>
                </div>
                <span className="shrink-0 text-sm text-slate-500">
                  Newest first
                </span>
              </div>

              {assessments.length === 0 ? (
                <p className="mt-4 rounded-xl bg-slate-50 p-4 text-base text-slate-500">
                  No symptom assessments submitted by this patient yet.
                </p>
              ) : (
                <div className="mt-4 space-y-4">
                  {assessments.map((item) => (
                    <div
                      key={item.assessment_id}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-4"
                    >
                      <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                        <div className="flex min-w-0 flex-col items-start gap-2">
                          <span className="text-base font-bold text-slate-900">
                            Assessment #{item.assessment_id}
                          </span>
                          <div className="flex max-w-full flex-wrap gap-2">
                            <span className="max-w-full rounded-full bg-teal-100 px-2.5 py-0.5 text-sm font-semibold capitalize text-teal-800">
                              Coherence: {item.cluster_coherence}
                            </span>
                            {item.has_red_flags && (
                              <span className="max-w-full rounded-full bg-rose-100 px-2.5 py-0.5 text-sm font-semibold text-rose-800">
                                Red Flags: {item.red_flag_symptoms.join(", ")}
                              </span>
                            )}
                          </div>
                        </div>
                        <span className="shrink-0 text-sm text-slate-500">
                          {new Date(item.created_at).toLocaleString()}
                        </span>
                      </div>

                      <div className="mt-3">
                        <p className="text-base font-semibold text-slate-600">
                          Reported Symptoms:
                        </p>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {item.validated_symptoms.map((sym) => (
                            <span
                              key={sym.symptom_id}
                              className="rounded-full border border-blue-200 bg-white px-2.5 py-0.5 text-sm font-medium text-blue-800"
                            >
                              {sym.name} ({sym.severity}, {sym.duration_days}d)
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="mt-3 grid gap-2 border-t border-slate-200 pt-3 text-base text-slate-600 sm:grid-cols-2">
                        <div>
                          <span className="font-semibold text-slate-800">
                            Affected Systems:
                          </span>{" "}
                          {item.primary_affected_systems
                            .join(", ")
                            .replace(/_/g, " ") || "General"}
                        </div>
                        <div>
                          <span className="font-semibold text-slate-800">
                            Historical Snapshot Conditions:
                          </span>{" "}
                          {item.medical_history_context.chronic_conditions
                            .length > 0
                            ? item.medical_history_context.chronic_conditions.join(
                                ", "
                              )
                            : "None"}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
