import { ArrowRight, LogOut, Sprout } from "lucide-react";
import { Link, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function PublicLayout() {
  const { isAuthenticated, onboardingCompleted, logout } = useAuth();

  return (
    <div className="flex min-h-screen flex-col bg-white text-slate-900">
      <header className="sticky top-0 z-30 border-b border-border-subtle bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-forest-900 text-agri-400 shadow-xs">
              <Sprout className="h-5 w-5" />
            </span>
            <div>
              <span className="font-display text-lg font-bold tracking-tight text-forest-950">
                AGRONEX
              </span>
              <span className="ml-2 hidden rounded-full bg-agri-50 px-2 py-0.5 text-[11px] font-semibold text-agri-700 sm:inline-block">
                Karnataka
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 md:flex">
            <a href="/#capabilities" className="transition hover:text-forest-900">
              Capabilities
            </a>
            <a href="/#karnataka-focus" className="transition hover:text-forest-900">
              Karnataka Focus
            </a>
            <a href="/#architecture" className="transition hover:text-forest-900">
              Platform Trust
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            {isAuthenticated ? (
              <>
                <Link
                  to={onboardingCompleted ? "/dashboard" : "/onboarding"}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-4 py-2 text-sm font-semibold text-white shadow-xs transition hover:bg-forest-800"
                >
                  <span>{onboardingCompleted ? "Dashboard" : "Complete Onboarding"}</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <button
                  type="button"
                  onClick={logout}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle px-3 py-2 text-sm font-semibold text-slate-700 transition hover:bg-surface-muted"
                >
                  <LogOut className="h-4 w-4" />
                  <span className="hidden sm:inline">Sign Out</span>
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg px-3 py-2 text-sm font-semibold text-forest-900 transition hover:bg-surface-muted"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-4 py-2 text-sm font-semibold text-white shadow-xs transition hover:bg-forest-800"
                >
                  <span>Get Started</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-border-subtle bg-surface-canvas py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-500 sm:flex-row sm:px-6 lg:px-8">
          <div className="flex items-center gap-2 font-medium text-forest-900">
            <Sprout className="h-4 w-4 text-agri-600" />
            <span>AGRONEX &mdash; AI Smart Farming Intelligence Platform</span>
          </div>
          <p>Designed for small and marginal farmers in Karnataka, India.</p>
        </div>
      </footer>
    </div>
  );
}
