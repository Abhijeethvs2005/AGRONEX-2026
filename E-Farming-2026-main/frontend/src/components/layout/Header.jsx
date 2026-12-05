import {
  Bell,
  Languages,
  LogIn,
  LogOut,
  Menu,
  RefreshCw,
  ShieldAlert,
  User,
  Wifi,
  WifiOff,
} from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { PAGE_METADATA, SIDEBAR_NAV_GROUPS } from "../../config/navigation";
import { useAppContext } from "../../context/AppContext";
import { useAuth } from "../../context/AuthContext";
import { useLanguage } from "../../context/LanguageContext";
import { useApiHealth } from "../../hooks/useApiHealth";

export function Header() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { setMobileMenuOpen, sidebarCollapsed, setSidebarCollapsed } = useAppContext();
  const { isAuthenticated, user, profile, logout } = useAuth();
  const { language, supportedLanguages, setLanguage, t } = useLanguage();
  const {
    data: health,
    loading: healthLoading,
    error: healthError,
    refetch,
  } = useApiHealth();

  const navItem = SIDEBAR_NAV_GROUPS.flatMap((g) => g.items).find((i) => i.path === pathname);
  const meta = PAGE_METADATA[pathname] || {
    title: "AGRONEX",
    subtitle: "Smart Farming Intelligence Platform",
  };
  const localizedTitle = navItem?.titleKey ? t(navItem.titleKey, meta.title) : meta.title;

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <header className="sticky top-0 z-30 border-b border-border-subtle bg-surface-canvas/90 backdrop-blur-md">
      <div className="flex h-16 items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        {/* Left: Menu toggles (mobile + desktop sidebar) + Page title */}
        <div className="flex min-w-0 items-center gap-3">
          <button
            type="button"
            onClick={() => setMobileMenuOpen(true)}
            aria-label="Open navigation menu"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-border-subtle bg-white text-forest-900 shadow-xs transition hover:bg-surface-muted lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>

          <button
            type="button"
            onClick={() => setSidebarCollapsed((prev) => !prev)}
            aria-label={sidebarCollapsed ? "Expand navigation sidebar" : "Collapse navigation sidebar"}
            className="hidden h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-border-subtle bg-white text-forest-900 shadow-xs transition hover:bg-surface-muted lg:inline-flex"
          >
            <Menu className="h-4.5 w-4.5" />
          </button>

          <div className="min-w-0">
            <h1 className="truncate font-display text-base font-bold text-forest-950 sm:text-lg">
              {localizedTitle}
            </h1>
            <p className="hidden truncate text-xs text-slate-500 sm:block">
              {meta.subtitle}
            </p>
          </div>
        </div>

        {/* Right: Language Switcher, Live API Health, Notifications, Auth Status */}
        <div className="flex shrink-0 items-center gap-2">
          <label className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-surface-canvas px-2 py-1.5 text-xs font-medium text-forest-950">
            <Languages className="h-3.5 w-3.5 shrink-0 text-agri-700" />
            <span className="sr-only">{t("header.language")}</span>
            <select
              aria-label={t("header.language")}
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              className="max-w-[110px] bg-transparent font-semibold text-forest-950 outline-none sm:max-w-[140px]"
            >
              {supportedLanguages.map((lang) => (
                <option key={lang.value} value={lang.value}>
                  {lang.label}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            onClick={refetch}
            title={
              healthError
                ? `Backend check failed: ${healthError}`
                : "Refresh backend health status"
            }
            className="inline-flex items-center gap-1.5 rounded-full border border-border-subtle bg-surface-canvas px-2.5 py-1 text-xs font-medium text-slate-700 transition hover:bg-surface-muted"
          >
            {healthLoading ? (
              <>
                <RefreshCw className="h-3.5 w-3.5 animate-spin text-slate-500" />
                <span className="hidden sm:inline">API Checking</span>
              </>
            ) : healthError ? (
              <>
                <WifiOff className="h-3.5 w-3.5 text-amber-600" />
                <span className="hidden sm:inline text-amber-700">{t("header.apiOffline")}</span>
              </>
            ) : (
              <>
                <Wifi className="h-3.5 w-3.5 text-agri-600" />
                <span className="hidden sm:inline text-agri-700">
                  {health?.status === "ok" ? t("header.apiOk") : `API ${health?.status || "ok"}`}
                </span>
              </>
            )}
          </button>

          <Link
            to="/notifications"
            aria-label="Notifications"
            className="relative inline-flex h-9 w-9 items-center justify-center rounded-lg border border-border-subtle bg-white text-slate-600 transition hover:bg-surface-muted hover:text-forest-900"
          >
            <Bell className="h-4 w-4" />
            <span className="sr-only">Notifications</span>
          </Link>

          {isAuthenticated && user ? (
            <div className="flex items-center gap-2">
              <Link
                to="/settings"
                className="inline-flex items-center gap-1.5 rounded-lg border border-agri-200 bg-agri-50 px-3 py-1.5 text-xs font-semibold text-forest-900 transition hover:bg-agri-100"
              >
                <User className="h-3.5 w-3.5 text-agri-700" />
                <span className="hidden md:inline max-w-[140px] truncate">
                  {profile?.full_name || user.email || "Farmer"}
                </span>
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                title="Sign out"
                className="inline-flex h-9 items-center gap-1 rounded-lg border border-border-subtle bg-white px-2.5 text-xs font-semibold text-slate-700 transition hover:bg-rose-50 hover:text-rose-700"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{t("header.logout")}</span>
              </button>
            </div>
          ) : (
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-white px-3 py-1.5 text-xs font-semibold text-forest-900 transition hover:bg-agri-50"
            >
              <ShieldAlert className="h-3.5 w-3.5 text-amber-600" />
              <span className="hidden md:inline">{t("header.signIn")}</span>
              <LogIn className="h-3.5 w-3.5 text-forest-700 md:hidden" />
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
