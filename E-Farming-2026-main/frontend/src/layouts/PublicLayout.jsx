import { ArrowRight, LogOut } from "lucide-react";
import { Link, Outlet } from "react-router-dom";
import { AgronexLogo } from "../components/brand/AgronexLogo";
import { useAuth } from "../context/AuthContext";

export function PublicLayout() {
  const { isAuthenticated, onboardingCompleted, logout } = useAuth();

  return (
    <div className="flex min-h-screen flex-col bg-surface-canvas text-charcoal-900">
      <header className="sticky top-0 z-30 border-b border-border-subtle bg-surface-canvas/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <AgronexLogo subtitle="Karnataka" />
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

      <footer className="border-t border-border-subtle bg-surface-cream py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 text-xs text-slate-600 sm:flex-row sm:px-6 lg:px-8">
          <AgronexLogo subtitle="Smart Farming Intelligence Platform" />
          <p>Designed for small and marginal farmers in Karnataka, India.</p>
        </div>
      </footer>
    </div>
  );
}
