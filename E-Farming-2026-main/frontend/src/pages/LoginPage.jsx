import { AlertCircle, ArrowRight, Loader2, Lock, Mail } from "lucide-react";
import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AgronexLogo } from "../components/brand/AgronexLogo";
import { AuthVisualPanel } from "../components/brand/AuthVisualPanel";
import { MotionPage } from "../components/motion/MotionPrimitives";
import { useAuth } from "../context/AuthContext";

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const validate = () => {
    const errors = {};
    if (!email.trim() || !email.includes("@")) {
      errors.email = "Enter a valid email address";
    }
    if (!password) {
      errors.password = "Password is required";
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
      const { session, identity } = await login({
        email: email.trim().toLowerCase(),
        password,
      });

      const onboarded = Boolean(
        identity?.onboarding_completed ?? session?.user?.onboarding_completed,
      );
      const fromPath = location.state?.from?.pathname;
      if (!onboarded) {
        navigate("/onboarding", { replace: true });
      } else {
        navigate(fromPath && fromPath !== "/login" ? fromPath : "/dashboard", {
          replace: true,
        });
      }
    } catch (err) {
      setServerError(err?.message || "Sign in failed. Verify your credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-8rem)] items-center justify-center bg-surface-canvas px-4 py-8 sm:px-6 lg:px-8">
      <MotionPage className="mx-auto grid w-full max-w-5xl gap-6 lg:grid-cols-12">
        <AuthVisualPanel
          headline="Welcome back to your smart farm workspace."
          subtext="Sign in to access your registered Karnataka parcels, crop plans, mandi rates, weather advisories, and financial reports."
        />

        <div className="flex items-center lg:col-span-6">
          <div className="w-full rounded-3xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] sm:p-9">
            <div className="lg:hidden">
              <AgronexLogo subtitle="Karnataka Smart Farm" />
            </div>

            <div className="mt-4 lg:mt-0">
              <span className="inline-block rounded-full bg-agri-50 px-3 py-1 text-[11px] font-semibold text-agri-700">
                Farmer Workspace Access
              </span>
              <h1 className="mt-2.5 font-display text-2xl font-extrabold text-forest-950">
                Sign in to AGRONEX
              </h1>
              <p className="mt-1 text-xs text-slate-500">
                Secured with Supabase Auth
              </p>
            </div>

            {location.state?.registrationMessage && (
              <div className="mt-5 rounded-xl border border-agri-200 bg-agri-50 px-3.5 py-2.5 text-xs text-forest-900">
                {location.state.registrationMessage}
              </div>
            )}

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
                  htmlFor="login-email"
                  className="block text-xs font-semibold text-slate-700"
                >
                  Email Address
                </label>
                <div className="relative mt-1.5">
                  <Mail className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="login-email"
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="farmer@example.com"
                    className="w-full rounded-xl border border-border-subtle bg-surface-canvas/50 py-2.5 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:bg-white focus:ring-2 focus:ring-agri-100"
                  />
                </div>
                {fieldErrors.email && (
                  <p className="mt-1 text-xs text-rose-600">{fieldErrors.email}</p>
                )}
              </div>

              <div>
                <label
                  htmlFor="login-password"
                  className="block text-xs font-semibold text-slate-700"
                >
                  Password
                </label>
                <div className="relative mt-1.5">
                  <Lock className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    id="login-password"
                    type="password"
                    autoComplete="current-password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="w-full rounded-xl border border-border-subtle bg-surface-canvas/50 py-2.5 pl-9 pr-3 text-sm text-slate-900 outline-none transition focus:border-agri-600 focus:bg-white focus:ring-2 focus:ring-agri-100"
                  />
                </div>
                {fieldErrors.password && (
                  <p className="mt-1 text-xs text-rose-600">
                    {fieldErrors.password}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Signing in...</span>
                  </>
                ) : (
                  <>
                    <span>Sign In</span>
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>
            </form>

            <p className="mt-6 text-center text-xs text-slate-600">
              New to AGRONEX?{" "}
              <Link
                to="/register"
                className="font-semibold text-agri-700 hover:underline"
              >
                Create farmer account
              </Link>
            </p>
          </div>
        </div>
      </MotionPage>
    </div>
  );
}
