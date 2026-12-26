import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AlertCircle, Eye, EyeOff, Loader2, Lock, Mail, User as UserIcon } from "lucide-react";
import { AuthLayout } from "../components/AuthLayout";
import { useAuth } from "../context/AuthContext";
import { formatAuthErrorMessage } from "../services/api";
import type { RegisterPayload } from "../types/auth";

const ROLE_OPTIONS: Array<{ value: RegisterPayload["role"]; label: string; hint: string }> = [
  { value: "patient", label: "Patient", hint: "Symptom checker, medical history & personal health insights" },
  { value: "doctor", label: "Doctor", hint: "Administrator approval and patient permission are required to view records." },
  { value: "clinic", label: "Clinic", hint: "Administrator approval and patient permission are required to view records." },
];

interface RegisterFieldErrors {
  fullName?: string;
  email?: string;
  password?: string;
  confirmPassword?: string;
}

export function RegisterPage() {
  const { register, isAuthenticated } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<RegisterPayload["role"]>("patient");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<RegisterFieldErrors>({});

  useEffect(() => {
    if (isAuthenticated) {
      navigate("/dashboard", { replace: true });
    }
  }, [isAuthenticated, navigate]);

  const hasMinLen = password.length >= 8;
  const hasLetterAndDigit = /[A-Za-z]/.test(password) && /\d/.test(password);
  const activeRoleOption = ROLE_OPTIONS.find((item) => item.value === role);

  function validateForm(): boolean {
    const nextErrors: RegisterFieldErrors = {};
    if (fullName.trim().length < 2) {
      nextErrors.fullName = "Please enter your full name (at least 2 characters).";
    }
    if (!email.trim()) {
      nextErrors.email = "Email address is required.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = "Please enter a valid email address.";
    }
    if (!hasMinLen || !hasLetterAndDigit) {
      nextErrors.password = "Must be at least 8 characters with a letter and a number.";
    }
    if (!confirmPassword) {
      nextErrors.confirmPassword = "Please confirm your password.";
    } else if (password !== confirmPassword) {
      nextErrors.confirmPassword = "Passwords do not match.";
    }
    setFieldErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage(null);

    if (!validateForm()) {
      return;
    }

    setSubmitting(true);
    try {
      await register(
        {
          full_name: fullName.trim(),
          email: email.trim().toLowerCase(),
          password,
          role,
        },
        true
      );
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setErrorMessage(formatAuthErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Register as a Patient, Doctor, or Clinic to use MedAssist AI."
    >
      {errorMessage && (
        <div
          role="alert"
          className="mb-5 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-3 text-base text-rose-800"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span className="font-medium">{errorMessage}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <div>
          <label htmlFor="reg-name" className="mb-1.5 block text-sm font-semibold text-slate-700">
            Full Name
          </label>
          <div className="relative">
            <UserIcon className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              id="reg-name"
              name="name"
              autoComplete="name"
              maxLength={120}
              type="text"
              required
              value={fullName}
              onChange={(e) => {
                setFullName(e.target.value);
                if (fieldErrors.fullName) setFieldErrors((p) => ({ ...p, fullName: undefined }));
              }}
              placeholder="Dr. Meera Nair"
              aria-invalid={Boolean(fieldErrors.fullName)}
              aria-describedby={fieldErrors.fullName ? "reg-name-error" : undefined}
              className={`w-full rounded-xl border bg-slate-50/60 py-2.5 pl-10 pr-3.5 text-base text-slate-900 outline-none transition focus:bg-white focus:ring-3 ${
                fieldErrors.fullName
                  ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/15"
                  : "border-slate-200 focus:border-teal-600 focus:ring-teal-600/15"
              }`}
            />
          </div>
          {fieldErrors.fullName && (
            <p id="reg-name-error" className="mt-1 text-sm font-medium text-rose-600">{fieldErrors.fullName}</p>
          )}
        </div>

        <div>
          <label htmlFor="reg-email" className="mb-1.5 block text-sm font-semibold text-slate-700">
            Email Address
          </label>
          <div className="relative">
            <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              id="reg-email"
              name="email"
              autoComplete="email"
              type="email"
              required
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                if (fieldErrors.email) setFieldErrors((p) => ({ ...p, email: undefined }));
              }}
              placeholder="name@hospital.org"
              aria-invalid={Boolean(fieldErrors.email)}
              aria-describedby={fieldErrors.email ? "reg-email-error" : undefined}
              className={`w-full rounded-xl border bg-slate-50/60 py-2.5 pl-10 pr-3.5 text-base text-slate-900 outline-none transition focus:bg-white focus:ring-3 ${
                fieldErrors.email
                  ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/15"
                  : "border-slate-200 focus:border-teal-600 focus:ring-teal-600/15"
              }`}
            />
          </div>
          {fieldErrors.email && (
            <p id="reg-email-error" className="mt-1 text-sm font-medium text-rose-600">{fieldErrors.email}</p>
          )}
        </div>

        <div>
          <span className="mb-1.5 block text-base font-semibold text-slate-700">Account Role</span>
          <div className="grid gap-2 sm:grid-cols-3">
            {ROLE_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => setRole(option.value)}
                aria-pressed={role === option.value}
                className={`rounded-xl border px-3 py-2 text-sm font-semibold transition ${
                  role === option.value
                    ? "border-teal-600 bg-teal-50 text-teal-800 ring-2 ring-teal-600/20"
                    : "border-slate-200 bg-white text-slate-600 hover:border-slate-300"
                }`}
              >
                {option.label}
              </button>
            ))}
          </div>
          {activeRoleOption && (
            <p className="mt-1.5 text-sm text-slate-500">{activeRoleOption.hint}</p>
          )}
        </div>

        <div>
          <label htmlFor="reg-password" className="mb-1.5 block text-sm font-semibold text-slate-700">
            Password
          </label>
          <div className="relative">
            <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              id="reg-password"
              name="password"
              autoComplete="new-password"
              type={showPassword ? "text" : "password"}
              required
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                if (fieldErrors.password) setFieldErrors((p) => ({ ...p, password: undefined }));
              }}
              placeholder="Minimum 8 chars with a number"
              aria-invalid={Boolean(fieldErrors.password)}
              aria-describedby={fieldErrors.password ? "reg-password-error reg-password-hint" : "reg-password-hint"}
              className={`w-full rounded-xl border bg-slate-50/60 py-2.5 pl-10 pr-14 text-base text-slate-900 outline-none transition focus:bg-white focus:ring-3 ${
                fieldErrors.password
                  ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/15"
                  : "border-slate-200 focus:border-teal-600 focus:ring-teal-600/15"
              }`}
            />
            <button
              type="button"
              onClick={() => setShowPassword((prev) => !prev)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
              className="absolute right-1 top-1/2 flex -translate-y-1/2 items-center justify-center rounded-lg text-slate-500 hover:text-slate-600 focus:outline-none focus:ring-2 focus:ring-teal-500"
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
          <div id="reg-password-hint" className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 text-sm">
            <span className={hasMinLen ? "font-medium text-teal-700" : "text-slate-500"}>
              • 8+ characters
            </span>
            <span className={hasLetterAndDigit ? "font-medium text-teal-700" : "text-slate-500"}>
              • Letter &amp; number
            </span>
          </div>
          {fieldErrors.password && (
            <p id="reg-password-error" className="mt-1 text-sm font-medium text-rose-600">{fieldErrors.password}</p>
          )}
        </div>

        <div>
          <label
            htmlFor="reg-confirm"
            className="mb-1.5 block text-sm font-semibold text-slate-700"
          >
            Confirm Password
          </label>
          <div className="relative">
            <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              id="reg-confirm"
              name="confirmPassword"
              autoComplete="new-password"
              type={showPassword ? "text" : "password"}
              required
              value={confirmPassword}
              onChange={(e) => {
                setConfirmPassword(e.target.value);
                if (fieldErrors.confirmPassword) {
                  setFieldErrors((p) => ({ ...p, confirmPassword: undefined }));
                }
              }}
              placeholder="Re-enter your password"
              aria-invalid={Boolean(fieldErrors.confirmPassword)}
              aria-describedby={fieldErrors.confirmPassword ? "reg-confirm-error" : undefined}
              className={`w-full rounded-xl border bg-slate-50/60 py-2.5 pl-10 pr-3.5 text-base text-slate-900 outline-none transition focus:bg-white focus:ring-3 ${
                fieldErrors.confirmPassword
                  ? "border-rose-400 focus:border-rose-500 focus:ring-rose-500/15"
                  : "border-slate-200 focus:border-teal-600 focus:ring-teal-600/15"
              }`}
            />
          </div>
          {fieldErrors.confirmPassword && (
            <p id="reg-confirm-error" className="mt-1 text-sm font-medium text-rose-600">{fieldErrors.confirmPassword}</p>
          )}
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-teal-700 px-4 py-2.5 text-sm font-semibold text-white shadow-sm shadow-teal-700/20 transition hover:bg-teal-800 focus:outline-none focus:ring-4 focus:ring-teal-600/25 disabled:cursor-not-allowed disabled:opacity-70"
        >
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Creating account…
            </>
          ) : (
            "Create Account"
          )}
        </button>
      </form>

      <p className="mt-6 text-center text-base text-slate-600">
        Already have an account?{" "}
        <Link to="/login" className="font-semibold text-teal-700 hover:text-teal-800 hover:underline">
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
