import { AlertCircle, Loader2, Lock, Mail, Phone, Sprout, User } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { LANGUAGE_OPTIONS } from "../config/karnatakaOptions";
import { useAuth } from "../context/AuthContext";

export function RegisterPage() {
  const navigate = useNavigate();
  const { register } = useAuth();

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    phone: "",
    preferred_language: "en",
    password: "",
    confirmPassword: "",
  });
  const [fieldErrors, setFieldErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const validate = () => {
    const errors = {};
    if (form.full_name.trim().length < 2) {
      errors.full_name = "Full name must be at least 2 characters";
    }
    if (!form.email.trim() || !form.email.includes("@")) {
      errors.email = "Enter a valid email address";
    }
    if (form.password.length < 8) {
      errors.password = "Password must be at least 8 characters";
    }
    if (form.password !== form.confirmPassword) {
      errors.confirmPassword = "Passwords do not match";
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError("");
    if (!validate()) return;

    setSubmitting(true);
    try {
      const { registration } = await register({
        full_name: form.full_name.trim(),
        email: form.email.trim().toLowerCase(),
        phone: form.phone.trim() || null,
        preferred_language: form.preferred_language,
        state: "Karnataka",
        password: form.password,
      });

      if (registration?.session?.access_token) {
        navigate("/onboarding", { replace: true });
      } else {
        navigate("/login", {
          replace: true,
          state: {
            registrationMessage:
              "Account created. Please verify your email in Supabase and then sign in.",
          },
        });
      }
    } catch (err) {
      setServerError(err?.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-8rem)] items-center justify-center bg-surface-canvas px-4 py-12">
      <div className="w-full max-w-lg rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] sm:p-8">
        <div className="flex items-center gap-2.5">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-forest-900 text-agri-400">
            <Sprout className="h-5 w-5" />
          </span>
          <div>
            <h1 className="font-display text-xl font-bold text-forest-950">
              Create your AGRONEX account
            </h1>
            <p className="text-xs text-slate-500">
              Karnataka Smart Farming Intelligence &bull; Powered by Supabase Auth
            </p>
          </div>
        </div>

        {serverError && (
          <div
            role="alert"
            className="mt-5 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{serverError}</span>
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
                value={form.full_name}
                onChange={handleChange("full_name")}
                placeholder="e.g., Ramesh Gowda"
                className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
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
                  value={form.email}
                  onChange={handleChange("email")}
                  placeholder="farmer@example.com"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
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
                  value={form.phone}
                  onChange={handleChange("phone")}
                  placeholder="+91 98450 12345"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
              </div>
            </div>
          </div>

          <div>
            <label
              htmlFor="reg-lang"
              className="block text-xs font-semibold text-slate-700"
            >
              Preferred Language
            </label>
            <select
              id="reg-lang"
              value={form.preferred_language}
              onChange={handleChange("preferred_language")}
              className="mt-1.5 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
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
                  value={form.password}
                  onChange={handleChange("password")}
                  placeholder="Min. 8 characters"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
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
                  value={form.confirmPassword}
                  onChange={handleChange("confirmPassword")}
                  placeholder="Re-enter password"
                  className="w-full rounded-xl border border-border-subtle bg-white py-2 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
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
              <span>Create Account &amp; Continue</span>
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
  );
}
