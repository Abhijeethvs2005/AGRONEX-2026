import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Loader2,
  Lock,
  Mail,
  Phone,
  RefreshCw,
  User,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AgronexLogo } from "../components/brand/AgronexLogo";
import { AuthVisualPanel } from "../components/brand/AuthVisualPanel";
import { MotionPage } from "../components/motion/MotionPrimitives";
import { LANGUAGE_OPTIONS } from "../config/karnatakaOptions";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { resendConfirmationEmail } from "../services/authService";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function formatRegistrationError(err) {
  const code = err?.code || "";
  if (code === "email_rate_limit_exceeded") {
    return {
      tone: "warning",
      showLoginLink: true,
      text:
        err.message ||
        "Too many verification emails were sent recently. Please wait a few minutes and try again, or sign in if your account already exists.",
    };
  }
  if (code === "confirmation_cooldown") {
    return {
      tone: "warning",
      showLoginLink: false,
      text:
        err.message ||
        "A confirmation email was recently sent. Please check your inbox or wait before retrying.",
    };
  }
  if (
    code === "email_already_registered" ||
    code === "phone_already_registered" ||
    code === "account_conflict"
  ) {
    return {
      tone: "warning",
      showLoginLink: true,
      text:
        err.message ||
        "An account with this email or phone number already exists. Please sign in instead.",
    };
  }
  if (code === "invalid_email") {
    return {
      tone: "error",
      showLoginLink: false,
      text: err.message || "Please enter a valid email address.",
    };
  }
  if (code === "weak_password") {
    return {
      tone: "error",
      showLoginLink: false,
      text:
        err.message ||
        "Password is too weak. Use at least 8 characters with letters and numbers.",
    };
  }
  if (err?.isNetworkError || code === "auth_service_unavailable") {
    return {
      tone: "error",
      showLoginLink: false,
      text:
        err?.message ||
        "Unable to reach the AGRONEX authentication service. Please check your connection and try again.",
    };
  }
  return {
    tone: "error",
    showLoginLink: false,
    text: err?.message || "Registration failed. Please check your details and try again.",
  };
}

export function RegisterPage() {
  const navigate = useNavigate();
  const { register } = useAuth();
  const { language, setLanguage, t } = useLanguage();

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    preferred_language: language || "en",
    password: "",
    confirmPassword: "",
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [serverAlert, setServerAlert] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [pendingConfirmationEmail, setPendingConfirmationEmail] = useState("");
  const [confirmationMessage, setConfirmationMessage] = useState("");
  const [cooldownSeconds, setCooldownSeconds] = useState(0);
  const [resending, setResending] = useState(false);
  const [resendFeedback, setResendFeedback] = useState("");
  const [resendError, setResendError] = useState("");

  // Synchronous guard against double-clicks or rapid Enter key submissions
  const inFlightRef = useRef(false);

  useEffect(() => {
    if (cooldownSeconds <= 0) return undefined;
    const timer = window.setInterval(() => {
      setCooldownSeconds((prev) => (prev > 1 ? prev - 1 : 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldownSeconds]);

  const handleChange = (field) => (e) => {
    const val = e.target.value;
    setForm((prev) => ({ ...prev, [field]: val }));
    if (field === "preferred_language") {
      setLanguage(val, { persistToProfile: false });
    }
  };

  const validate = () => {
    const errors = {};
    if (form.full_name.trim().length < 2) {
      errors.full_name = "Full name must be at least 2 characters";
    }
    const cleanEmail = form.email.trim().toLowerCase();
    if (!EMAIL_PATTERN.test(cleanEmail)) {
      errors.email = "Enter a valid email address (e.g., farmer@example.com)";
    }
    if (form.password.length < 8) {
      errors.password = "Password must be at least 8 characters";
    } else if (!/[a-zA-Z]/.test(form.password) || !/[0-9!@#$%^&*]/.test(form.password)) {
      errors.password = "Use at least 8 characters with letters and a number or symbol";
    }
    if (form.password !== form.confirmPassword) {
      errors.confirmPassword = "Passwords do not match";
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (inFlightRef.current || submitting) return;

    setServerAlert(null);
    if (!validate()) return;

    inFlightRef.current = true;
    setSubmitting(true);
    try {
      const cleanEmail = form.email.trim().toLowerCase();
      const { registration } = await register({
        full_name: form.full_name.trim(),
        email: cleanEmail,
        phone: form.phone.trim() || null,
        preferred_language: form.preferred_language,
        state: "Karnataka",
        password: form.password,
      });

      if (registration?.session?.access_token) {
        navigate("/onboarding", { replace: true });
      } else {
        setPendingConfirmationEmail(cleanEmail);
        setConfirmationMessage(
          registration?.message ||
            "Account created. Please verify your email using the link sent to your inbox, then sign in.",
        );
        setCooldownSeconds(60);
      }
    } catch (err) {
      setServerAlert(formatRegistrationError(err));
    } finally {
      inFlightRef.current = false;
      setSubmitting(false);
    }
  };

  const handleResendConfirmation = async () => {
    if (!pendingConfirmationEmail || cooldownSeconds > 0 || resending) return;
    setResendFeedback("");
    setResendError("");
    setResending(true);
    try {
      const res = await resendConfirmationEmail({ email: pendingConfirmationEmail });
      setResendFeedback(
        res?.message || "Verification email sent. Please check your inbox and spam folder.",
      );
      setCooldownSeconds(res?.cooldown_seconds || 60);
    } catch (err) {
      const mapped = formatRegistrationError(err);
      setResendError(mapped.text);
      if (err?.code === "confirmation_cooldown" || err?.code === "email_rate_limit_exceeded") {
        setCooldownSeconds((prev) => (prev > 0 ? prev : 60));
      }
    } finally {
      setResending(false);
    }
  };

  if (pendingConfirmationEmail) {
    return (
      <div className="flex min-h-[calc(100vh-8rem)] items-center justify-center bg-surface-canvas px-4 py-12">
        <div className="w-full max-w-lg rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] sm:p-8">
          <div className="flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
              <CheckCircle2 className="h-6 w-6" />
            </span>
            <div>
              <h1 className="font-display text-xl font-bold text-forest-950">
                Confirm your email address
              </h1>
              <p className="text-xs text-slate-500">{pendingConfirmationEmail}</p>
            </div>
          </div>

          <p className="mt-4 text-sm leading-relaxed text-slate-700">
            {confirmationMessage}
          </p>

          {resendFeedback && (
            <div className="mt-4 rounded-xl border border-agri-200 bg-agri-50 px-3.5 py-2.5 text-xs text-forest-900">
              {resendFeedback}
            </div>
          )}

          {resendError && (
            <div
              role="alert"
              className="mt-4 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-900"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
              <span>{resendError}</span>
            </div>
          )}

          <div className="mt-6 flex flex-col gap-3 sm:flex-row">
            <button
              type="button"
              onClick={handleResendConfirmation}
              disabled={cooldownSeconds > 0 || resending}
              className="inline-flex flex-1 items-center justify-center gap-2 rounded-xl border border-border-subtle bg-white px-4 py-2.5 text-xs font-semibold text-forest-900 transition hover:bg-surface-muted disabled:cursor-not-allowed disabled:opacity-60"
            >
              {resending ? (
                <>
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  <span>Sending...</span>
                </>
              ) : cooldownSeconds > 0 ? (
                <>
                  <Clock className="h-3.5 w-3.5 text-slate-500" />
                  <span>Resend available in {cooldownSeconds}s</span>
                </>
              ) : (
                <>
                  <RefreshCw className="h-3.5 w-3.5" />
                  <span>Resend confirmation email</span>
                </>
              )}
            </button>

            <Link
              to="/login"
              state={{
                registrationMessage:
                  "After confirming your email from your inbox, sign in below.",
              }}
              className="inline-flex flex-1 items-center justify-center rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-forest-800"
            >
              Go to Sign In
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-[calc(100vh-8rem)] items-center justify-center bg-surface-canvas px-4 py-8 sm:px-6 lg:px-8">
      <MotionPage className="mx-auto grid w-full max-w-5xl gap-6 lg:grid-cols-12">
        <AuthVisualPanel
          headline="Create your digital farming command workspace."
          subtext="Register once to track crop seasons, field expenses & income, government subsidies, taluk weather, and expert consultations in your preferred language."
        />

        <div className="flex items-center lg:col-span-6">
          <div className="w-full rounded-3xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] sm:p-8">
            <div className="lg:hidden">
              <AgronexLogo subtitle="Karnataka Smart Farm" />
            </div>

            <div className="mt-4 lg:mt-0">
              <span className="inline-block rounded-full bg-agri-50 px-3 py-1 text-[11px] font-semibold text-agri-700">
                Free Farmer Registration
              </span>
              <h1 className="mt-2.5 font-display text-2xl font-extrabold text-forest-950">
                Create your AGRONEX account
              </h1>
              <p className="mt-1 text-xs text-slate-500">
                Karnataka Smart Farming Intelligence &bull; Powered by Supabase Auth
              </p>
            </div>

        {serverAlert && (
          <div
            role="alert"
            className={`mt-5 flex items-start gap-2 rounded-xl border px-3.5 py-2.5 text-xs ${
              serverAlert.tone === "warning"
                ? "border-amber-200 bg-amber-50 text-amber-950"
                : "border-rose-200 bg-rose-50 text-rose-800"
            }`}
          >
            <AlertCircle
              className={`mt-0.5 h-4 w-4 shrink-0 ${
                serverAlert.tone === "warning" ? "text-amber-700" : "text-rose-600"
              }`}
            />
            <div className="space-y-1">
              <p>{serverAlert.text}</p>
              {serverAlert.showLoginLink && (
                <Link
                  to="/login"
                  className="inline-block font-semibold text-forest-900 underline"
                >
                  Sign in instead &rarr;
                </Link>
              )}
            </div>
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="mt-6 space-y-4">
          <div>
            <label
              htmlFor="reg-name"
              className="block text-xs font-semibold text-slate-700"
            >
              Full Name *
            </label>
            <div className="relative mt-1.5">
              <User className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                id="reg-name"
                type="text"
                disabled={submitting}
                value={form.full_name}
                onChange={handleChange("full_name")}
                placeholder="e.g., Ramesh Gowda"
                className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100 disabled:bg-slate-50"
              />
            </div>
            {fieldErrors.full_name && (
              <p className="mt-1 text-xs text-rose-600">{fieldErrors.full_name}</p>
            )}
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="reg-email"
                className="block text-xs font-semibold text-slate-700"
              >
                Email Address *
              </label>
              <div className="relative mt-1.5">
                <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="reg-email"
                  type="email"
                  autoComplete="email"
                  disabled={submitting}
                  value={form.email}
                  onChange={handleChange("email")}
                  placeholder="farmer@example.com"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100 disabled:bg-slate-50"
                />
              </div>
              {fieldErrors.email && (
                <p className="mt-1 text-xs text-rose-600">{fieldErrors.email}</p>
              )}
            </div>

            <div>
              <label
                htmlFor="reg-phone"
                className="block text-xs font-semibold text-slate-700"
              >
                Phone Number (Optional)
              </label>
              <div className="relative mt-1.5">
                <Phone className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="reg-phone"
                  type="tel"
                  disabled={submitting}
                  value={form.phone}
                  onChange={handleChange("phone")}
                  placeholder="+91 98450 12345"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100 disabled:bg-slate-50"
                />
              </div>
            </div>
          </div>

          <div>
            <label
              htmlFor="reg-lang"
              className="block text-xs font-semibold text-slate-700"
            >
              {t("register.preferredLanguage")}
            </label>
            <select
              id="reg-lang"
              disabled={submitting}
              value={form.preferred_language}
              onChange={handleChange("preferred_language")}
              className="mt-1.5 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100 disabled:bg-slate-50"
            >
              {LANGUAGE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="reg-password"
                className="block text-xs font-semibold text-slate-700"
              >
                Password *
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="reg-password"
                  type="password"
                  autoComplete="new-password"
                  disabled={submitting}
                  value={form.password}
                  onChange={handleChange("password")}
                  placeholder="Min. 8 characters"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100 disabled:bg-slate-50"
                />
              </div>
              {fieldErrors.password && (
                <p className="mt-1 text-xs text-rose-600">{fieldErrors.password}</p>
              )}
            </div>

            <div>
              <label
                htmlFor="reg-confirm"
                className="block text-xs font-semibold text-slate-700"
              >
                Confirm Password *
              </label>
              <div className="relative mt-1.5">
                <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  id="reg-confirm"
                  type="password"
                  autoComplete="new-password"
                  disabled={submitting}
                  value={form.confirmPassword}
                  onChange={handleChange("confirmPassword")}
                  placeholder="Re-enter password"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100 disabled:bg-slate-50"
                />
              </div>
              {fieldErrors.confirmPassword && (
                <p className="mt-1 text-xs text-rose-600">
                  {fieldErrors.confirmPassword}
                </p>
              )}
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Creating account...</span>
              </>
            ) : (
              <>
                <span>Create Account &amp; Continue</span>
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-slate-600">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-agri-700 hover:underline">
            Sign in
          </Link>
        </p>
          </div>
        </div>
      </MotionPage>
    </div>
  );
}
