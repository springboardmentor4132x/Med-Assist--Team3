import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ClipboardList,
  ChartNoAxesCombined,
  ChevronDown,
  Clock,
  FileText,
  HeartPulse,
  ShieldCheck,
  Stethoscope,
} from "lucide-react";
import { AppNavbar } from "../components/AppNavbar";
import { useAuth } from "../context/AuthContext";
import { getMyAuditLogsRequest } from "../services/api";
import type { AuditLogItem } from "../types/auth";

const EVENT_DISPLAY: Record<string, { label: string; summary: string }> = {
  login_success: { label: "Signed In", summary: "Signed in to MedAssist AI portal." },
  login_failed: { label: "Failed Sign-In", summary: "Invalid credentials attempt blocked." },
  login_locked: { label: "Account Locked", summary: "Temporary security lockout triggered." },
  register_success: { label: "Account Created", summary: "New MedAssist AI account registered." },
  logout: { label: "Signed Out", summary: "Signed out of active session securely." },
  token_refresh: { label: "Session Renewed", summary: "Active session extended securely." },
  profile_updated: { label: "Profile Updated", summary: "Account profile details updated." },
};

function formatAuditEvent(log: AuditLogItem): { label: string; summary: string } {
  const key = log.event_type.toLowerCase();
  if (EVENT_DISPLAY[key]) {
    return EVENT_DISPLAY[key];
  }
  const label = key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (ch) => ch.toUpperCase());
  const cleanDetail = log.detail.replace(/\s*\(\d+\s+token\(s\)\s+revoked\)/i, "");
  return { label, summary: cleanDetail };
}

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);
  const [logsError, setLogsError] = useState("");

  const isPatient = user?.role === "patient";
  const isAdmin = user?.role === "admin";

  const loadAdminAuditLogs = useCallback(async () => {
    if (!isAdmin) return;
    try {
      setLoadingLogs(true);
      setLogsError("");
      const logs = await getMyAuditLogsRequest();
      setAuditLogs(logs);
    } catch {
      setLogsError("Security activity could not be loaded. Please try again.");
    } finally {
      setLoadingLogs(false);
    }
  }, [isAdmin]);

  useEffect(() => {
    void loadAdminAuditLogs();
  }, [loadAdminAuditLogs]);

  if (!user) return null;

  return (
    <div className="min-h-screen bg-slate-50">
      <AppNavbar />

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
        {/* Welcome Banner */}
        <section className="relative overflow-hidden rounded-2xl border border-teal-100 bg-gradient-to-r from-teal-900 via-teal-800 to-cyan-900 p-6 text-white shadow-sm sm:p-8">
          <div className="relative z-10 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-400/20 px-3 py-1 text-sm font-semibold uppercase tracking-wider text-teal-200">
                <ShieldCheck className="h-3.5 w-3.5" />
                {user.role.toUpperCase()} PORTAL
              </span>
              <h1 className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">
                Welcome back, {user.full_name}
              </h1>
              <p className="mt-2 max-w-2xl text-base text-teal-100/90 sm:text-base">
                {isPatient
                  ? "Check symptoms, keep your health history up to date, and find the next step in your care."
                  : "Review symptoms, find authorized patient records, and manage your professional profile."}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate(isPatient ? "/symptoms" : "/patient-history")}
              className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-xl bg-white px-4 py-2.5 text-sm font-semibold text-teal-900 shadow-sm transition hover:bg-teal-50 sm:self-center"
            >
              <HeartPulse className="h-4 w-4 text-teal-700" />
              {isPatient ? "Check symptoms" : "Patient Records"}
            </button>
          </div>
        </section>

        {/* Primary Healthcare Clinical Actions */}
        <section aria-label="Your workspace" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {/* Action 1: Symptom Analysis */}
          <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-teal-500 hover:shadow-md">
            <div>
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                <HeartPulse className="h-6 w-6" />
              </div>
              <h2 className="mt-4 text-base font-bold text-slate-900">{isPatient ? "Check your symptoms" : "Patient access"}</h2>
              <p className="mt-1.5 text-base leading-relaxed text-slate-500">
                {isPatient ? "Tell us what you’re feeling, add how long it has lasted, and review possible causes and care guidance."
                  : isAdmin ? "Review provider accounts and manage approval before patients can share their records."
                  : "Check your provider approval and find patients who have granted you access."}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate(isPatient ? "/symptoms" : "/patient-access")}
              className="mt-5 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-800"
            >
              {isPatient ? "Start a check" : "Manage patient access"}
            </button>
          </div>

          {/* Action 2: Your health history / Patient Records (Role-Adapted) */}
          <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-teal-500 hover:shadow-md">
            <div>
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-cyan-50 text-cyan-700">
                <ClipboardList className="h-6 w-6" />
              </div>
              <h2 className="mt-4 text-base font-bold text-slate-900">
                {isPatient ? "Your health history" : "Find patient records"}
              </h2>
              <p className="mt-1.5 text-base leading-relaxed text-slate-500">
                {isPatient
                  ? "Keep conditions, medicines, allergies, past procedures, and daily habits in one place."
                  : "Look up authorized patient medical histories including baseline conditions, active medications, and allergy alerts."}
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate(isPatient ? "/medical-history" : "/patient-history")}
              className="mt-5 inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50/50 hover:text-teal-800"
            >
              {isPatient ? "Update health history" : "Find a patient"}
            </button>
            {isPatient && <Link to="/patient-access" className="mt-3 inline-flex min-h-11 items-center justify-center text-sm font-semibold text-teal-700 underline underline-offset-4">Manage record sharing</Link>}
          </div>
          {[
            { title: "Health reports", description: isPatient
                ? "Review your saved assessments and download a report to discuss with your care provider."
                : "Create and review reports for authorized patients.",
              action: "View reports", path: "/reports", icon: FileText },
            { title: "Health insights", description: isPatient
                ? "Explore your symptom trends, assessment history, and saved care guidance."
                : "Explore assessment trends and care insights for authorized patients.",
              action: "View analytics", path: "/analytics", icon: ChartNoAxesCombined },
          ].map(({ title, description, action, path, icon: Icon }) => (
            <div key={path} className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-teal-500 hover:shadow-md">
              <div>
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-teal-700"><Icon aria-hidden="true" className="h-6 w-6" /></div>
                <h2 className="mt-4 text-base font-bold text-slate-900">{title}</h2>
                <p className="mt-1.5 text-base leading-relaxed text-slate-500">{description}</p>
              </div>
              <button type="button" onClick={() => navigate(path)} className="mt-5 inline-flex w-full items-center justify-center rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-800">{action}</button>
            </div>
          ))}
        </section>

        {/* Admin-only Security Audit Overview */}
        {isAdmin && (
          <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-bold text-slate-900">Admin Security Activity</h2>
                <p className="mt-0.5 text-base text-slate-500">
                  Recent administrative sign-ins and security events.
                </p>
              </div>
              <Clock className="h-4 w-4 text-slate-500" />
            </div>

            {loadingLogs ? (
              <div className="mt-5 py-6 text-center text-base text-slate-500">
                Loading security activity…
              </div>
            ) : logsError ? (
              <div role="alert" className="mt-5 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
                <p>{logsError}</p>
                <button type="button" onClick={() => void loadAdminAuditLogs()} className="mt-2 rounded-lg border border-rose-300 px-3 py-2 font-semibold">Retry security activity</button>
              </div>
            ) : auditLogs.length === 0 ? (
              <div className="mt-5 rounded-xl bg-slate-50 py-6 text-center text-base text-slate-500">
                No recent security events recorded.
              </div>
            ) : (
              <div className="mt-4">
                <p className="mb-2 text-sm text-slate-500 md:hidden">Scroll horizontally to view all activity columns.</p>
                <div role="region" aria-label="Administrator security activity table" tabIndex={0} className="overflow-x-auto overscroll-x-contain rounded-lg focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700">
                  <table className="w-full min-w-[42rem] text-left text-base">
                    <thead className="whitespace-nowrap">
                      <tr className="border-b border-slate-200 text-slate-500">
                        <th className="py-2 pr-4 font-semibold">Activity</th>
                        <th className="py-2 pr-4 font-semibold">Status</th>
                        <th className="py-2 pr-4 font-semibold">Details</th>
                        <th className="py-2 font-semibold">Date &amp; Time</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {auditLogs.slice(0, 5).map((log) => {
                        const formatted = formatAuditEvent(log);
                        return (
                          <tr key={log.id} className="hover:bg-slate-50/70">
                            <td className="whitespace-nowrap py-2.5 pr-4 font-medium text-slate-800">
                              {formatted.label}
                            </td>
                            <td className="py-2.5 pr-4">
                              <span
                                className={`inline-flex whitespace-nowrap rounded-full px-2.5 py-0.5 text-sm font-semibold ${
                                  log.success
                                    ? "bg-emerald-50 text-emerald-700"
                                    : "bg-rose-50 text-rose-700"
                                }`}
                              >
                                {log.success ? "Verified" : "Blocked"}
                              </span>
                            </td>
                            <td className="py-2.5 pr-4 text-slate-600">{formatted.summary}</td>
                            <td className="whitespace-nowrap py-2.5 text-slate-500">
                              {new Date(log.created_at).toLocaleString()}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>
        )}

        <section aria-label="Safety information" className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600">
          <details className="group">
            <summary className="flex min-h-11 cursor-pointer items-center gap-3 rounded-md">
              <Stethoscope aria-hidden="true" className="h-4 w-4 shrink-0 text-slate-500" />
              <span className="min-w-0 flex-1">
                <span className="block font-semibold text-slate-800">Safety information</span>
                <span className="mt-0.5 block leading-relaxed">
                  MedAssist AI provides preliminary guidance and does not replace professional medical care.
                </span>
              </span>
              <span className="inline-flex shrink-0 items-center gap-1.5 font-medium text-teal-800">
                <span className="hidden sm:inline">Emergency information</span>
                <ChevronDown aria-hidden="true" className="h-4 w-4 transition-transform group-open:rotate-180" />
              </span>
            </summary>
            <div className="mt-3 border-t border-slate-100 pt-3">
              <h2 className="font-semibold text-slate-800">When to get urgent help</h2>
              <p className="mt-1 leading-relaxed">
                If you or someone you are assisting is experiencing severe emergency symptoms (such as acute chest pressure, sudden numbness or paralysis, severe shortness of breath, or uncontrolled bleeding), please contact emergency medical services (911 / 112) immediately.
              </p>
            </div>
          </details>
        </section>
      </main>
    </div>
  );
}
