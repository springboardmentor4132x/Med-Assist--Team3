import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CheckCircle2, ShieldCheck } from "lucide-react";
import { AppNavbar } from "../components/AppNavbar";
import { useAuth } from "../context/AuthContext";
import { ApiError, formatAuthErrorMessage } from "../services/api";
import {
  ACCESS_PAGE_SIZE,
  fetchAccessEntries,
  fetchAccessStatus,
  grantProviderAccess,
  revokeProviderAccess,
  updateProviderApproval,
  type AccessEntry,
  type AccessStatus,
} from "../services/patientAccess";

export function PatientAccessPage() {
  const { user } = useAuth();
  const [status, setStatus] = useState<AccessStatus | null>(null);
  const [entries, setEntries] = useState<AccessEntry[]>([]);
  const [email, setEmail] = useState("");
  const [offset, setOffset] = useState(0);
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const isPatient = user?.role === "patient";
  const isAdmin = user?.role === "admin";

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    async function load() {
      try {
        const current = await fetchAccessStatus();
        const rows =
          current.role === "patient"
            ? await fetchAccessEntries("grants", offset)
            : current.role === "admin"
              ? await fetchAccessEntries("providers", offset)
              : current.provider_approved
                ? await fetchAccessEntries("patients", offset)
                : [];
        if (active) {
          setStatus(current);
          setEntries(rows);
        }
      } catch (reason) {
        if (active) {
          setStatus(null);
          setEntries([]);
          setError(
            reason instanceof ApiError
              ? formatAuthErrorMessage(reason)
              : "Access details are unavailable. Please try again.",
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => {
      active = false;
    };
  }, [user?.id, user?.role, offset, revision]);

  async function change(action: () => Promise<unknown>, success: string) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
      setMessage(success);
      setOffset(0);
      setRevision((value) => value + 1);
    } catch (reason) {
      setError(
        reason instanceof ApiError
          ? formatAuthErrorMessage(reason)
          : "Your access settings could not be saved. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function grant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await change(
      () => grantProviderAccess(email.trim().toLowerCase()),
      "Provider access granted.",
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <AppNavbar />
      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        <header>
          <div className="flex items-center gap-2 text-teal-700">
            <ShieldCheck aria-hidden="true" className="h-5 w-5" />
            <span className="text-sm font-semibold">
              Privacy and permissions
            </span>
          </div>
          <h1 className="mt-2 text-2xl font-bold sm:text-3xl">
            Patient access
          </h1>
          <p className="mt-2 max-w-3xl text-base text-slate-600">
            {isPatient
              ? "Choose which approved doctors or clinics can view your saved health records. You can revoke access at any time."
              : isAdmin
                ? "Review provider identities before approving access. Each patient must also grant permission to an approved provider."
                : "Your account needs administrator approval. After approval, patients can grant you permission to review their records."}
          </p>
        </header>

        {error && (
          <div
            role="alert"
            className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-rose-800"
          >
            <AlertCircle
              aria-hidden="true"
              className="mt-0.5 h-5 w-5 shrink-0"
            />
            <div className="min-w-0 break-words">
              <p>{error}</p>
              {!status && (
                <button
                  type="button"
                  onClick={() => setRevision((value) => value + 1)}
                  className="mt-2 min-h-11 rounded-lg border border-rose-300 px-3 font-semibold"
                >
                  Retry access details
                </button>
              )}
            </div>
          </div>
        )}
        {message && (
          <p
            role="status"
            className="flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50 p-4 text-teal-800"
          >
            <CheckCircle2 aria-hidden="true" className="h-5 w-5 shrink-0" />
            {message}
          </p>
        )}

        {loading ? (
          <p role="status" className="rounded-xl bg-white p-6 text-slate-600">
            Loading access details...
          </p>
        ) : (
          status && (
            <>
              {isPatient && (
                <section className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6">
                  <h2 className="text-lg font-bold">Grant provider access</h2>
                  <p className="mt-1 text-sm text-slate-600">
                    Sharing covers saved medical history, assessments, reports
                    and care plans. Confirm the provider's email with your care
                    team first.
                  </p>
                  <form
                    onSubmit={grant}
                    className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end"
                  >
                    <div className="min-w-0 flex-1">
                      <label
                        htmlFor="provider-email"
                        className="mb-1 block text-sm font-semibold"
                      >
                        Provider email
                      </label>
                      <input
                        id="provider-email"
                        type="email"
                        autoComplete="off"
                        required
                        maxLength={255}
                        value={email}
                        onChange={(event) => setEmail(event.target.value)}
                        className="min-h-11 w-full min-w-0 rounded-xl border border-slate-300 px-3 focus:border-teal-700 focus:outline-none focus:ring-2 focus:ring-teal-100"
                      />
                    </div>
                    <button
                      type="submit"
                      disabled={busy}
                      className="min-h-11 rounded-xl bg-teal-700 px-4 py-2 font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
                    >
                      {busy ? "Saving..." : "Grant access"}
                    </button>
                  </form>
                </section>
              )}
              {!isPatient && !isAdmin && (
                <section
                  className={`rounded-2xl border p-5 ${status.provider_approved ? "border-teal-200 bg-teal-50" : "border-amber-200 bg-amber-50"}`}
                >
                  <h2 className="text-lg font-bold">
                    {status.provider_approved
                      ? "Provider account approved"
                      : "Administrator approval pending"}
                  </h2>
                  <p className="mt-1 text-sm">
                    {status.provider_approved
                      ? "Only patients who have granted you access appear below."
                      : "Contact the platform administrator to verify your provider account. No patient records are available until approval and patient permission are both in place."}
                  </p>
                  <button
                    type="button"
                    onClick={() => setRevision((value) => value + 1)}
                    className="mt-3 min-h-11 rounded-lg border border-current px-3 text-sm font-semibold"
                  >
                    Refresh approval status
                  </button>
                </section>
              )}
              {(isPatient || isAdmin || status.provider_approved) && (
                <section
                  aria-labelledby="access-list-title"
                  className="rounded-2xl border border-slate-200 bg-white p-5 sm:p-6"
                >
                  <h2 id="access-list-title" className="text-lg font-bold">
                    {isPatient
                      ? "Providers with access"
                      : isAdmin
                        ? "Provider accounts"
                        : "Patients who granted access"}
                  </h2>
                  {isAdmin && (
                    <p className="mt-1 text-sm text-slate-600">
                      Revoking approval also revokes existing patient
                      permissions. Patients must grant access again after
                      reapproval.
                    </p>
                  )}
                  {entries.length === 0 ? (
                    <p className="mt-4 text-slate-500">
                      {isPatient
                        ? "No providers have access to your records."
                        : isAdmin
                          ? "No provider accounts on this page."
                          : "No patients have granted access yet."}
                    </p>
                  ) : (
                    <ul className="mt-4 divide-y divide-slate-200">
                      {entries.map((entry) => (
                        <li
                          key={entry.id}
                          className="flex min-w-0 flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between"
                        >
                          <div className="min-w-0">
                            <p className="break-words font-semibold">
                              {entry.full_name}
                            </p>
                            {entry.email && (
                              <p className="break-all text-sm text-slate-600">
                                {entry.email}
                              </p>
                            )}
                            <p className="mt-1 text-sm text-slate-500">
                              {entry.role
                                ? `${entry.role === "doctor" ? "Doctor" : "Clinic"} · ${entry.provider_approved ? "Approved" : "Approval pending"}`
                                : `Patient #${entry.id}`}
                            </p>
                          </div>
                          {isPatient ? (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() =>
                                void change(
                                  () => revokeProviderAccess(entry.id),
                                  "Provider access revoked.",
                                )
                              }
                              className="min-h-11 shrink-0 rounded-xl border border-rose-200 px-4 py-2 text-sm font-semibold text-rose-700 disabled:opacity-50"
                              aria-label={`Revoke access for ${entry.full_name}`}
                            >
                              Revoke access
                            </button>
                          ) : isAdmin ? (
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() =>
                                void change(
                                  () =>
                                    updateProviderApproval(
                                      entry.id,
                                      !entry.provider_approved,
                                    ),
                                  entry.provider_approved
                                    ? "Provider approval and patient permissions revoked."
                                    : "Provider approved. Patient permission is still required.",
                                )
                              }
                              className="min-h-11 shrink-0 rounded-xl border border-teal-300 px-4 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50"
                              aria-label={`${entry.provider_approved ? "Revoke approval for" : "Approve"} ${entry.full_name}`}
                            >
                              {entry.provider_approved
                                ? "Revoke approval"
                                : "Approve provider"}
                            </button>
                          ) : (
                            <Link
                              to={`/patient-history?patient_id=${entry.id}`}
                              className="inline-flex min-h-11 shrink-0 items-center justify-center rounded-xl border border-teal-300 px-4 py-2 text-sm font-semibold text-teal-800"
                            >
                              Open patient lookup
                            </Link>
                          )}
                        </li>
                      ))}
                    </ul>
                  )}
                  <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                    <button
                      type="button"
                      disabled={busy || offset === 0}
                      onClick={() =>
                        setOffset((value) =>
                          Math.max(0, value - ACCESS_PAGE_SIZE),
                        )
                      }
                      className="min-h-11 rounded-lg border border-slate-200 px-3 text-sm font-semibold disabled:opacity-40"
                    >
                      Previous
                    </button>
                    <span className="text-sm text-slate-500">
                      Page {Math.floor(offset / ACCESS_PAGE_SIZE) + 1}
                    </span>
                    <button
                      type="button"
                      disabled={busy || entries.length < ACCESS_PAGE_SIZE}
                      onClick={() =>
                        setOffset((value) => value + ACCESS_PAGE_SIZE)
                      }
                      className="min-h-11 rounded-lg border border-slate-200 px-3 text-sm font-semibold disabled:opacity-40"
                    >
                      Next
                    </button>
                  </div>
                </section>
              )}
            </>
          )
        )}
      </main>
    </div>
  );
}
