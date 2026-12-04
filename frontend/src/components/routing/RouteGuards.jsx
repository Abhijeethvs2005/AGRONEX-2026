import { Loader2 } from "lucide-react";
import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

function AuthLoadingScreen() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface-canvas">
      <div className="flex items-center gap-3 rounded-xl border border-border-subtle bg-white px-5 py-3.5 text-sm font-medium text-forest-900 shadow-xs">
        <Loader2 className="h-4 w-4 animate-spin text-agri-600" />
        <span>Verifying session...</span>
      </div>
    </div>
  );
}

export function ProtectedRoute({ requireOnboarding = true }) {
  const location = useLocation();
  const { isAuthenticated, onboardingCompleted, authLoading } = useAuth();

  if (authLoading) {
    return <AuthLoadingScreen />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  if (
    requireOnboarding &&
    !onboardingCompleted &&
    location.pathname !== "/onboarding"
  ) {
    return <Navigate to="/onboarding" replace />;
  }

  return <Outlet />;
}

export function PublicOnlyRoute() {
  const { isAuthenticated, onboardingCompleted, authLoading } = useAuth();

  if (authLoading) {
    return <AuthLoadingScreen />;
  }

  if (isAuthenticated) {
    return (
      <Navigate
        to={onboardingCompleted ? "/dashboard" : "/onboarding"}
        replace
      />
    );
  }

  return <Outlet />;
}
