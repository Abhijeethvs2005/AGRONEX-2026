import { Navigate, Route, Routes } from "react-router-dom";
import {
  ProtectedRoute,
  PublicOnlyRoute,
} from "./components/routing/RouteGuards";
import { AppLayout } from "./layouts/AppLayout";
import { PublicLayout } from "./layouts/PublicLayout";
import { AssistantPage } from "./pages/AssistantPage";
import { CropDoctorPage } from "./pages/CropDoctorPage";
import { CropPlannerPage } from "./pages/CropPlannerPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ExpensesPage } from "./pages/ExpensesPage";
import { FarmDetailPage } from "./pages/FarmDetailPage";
import { FarmFinancePage } from "./pages/FarmFinancePage";
import { FarmsPage } from "./pages/FarmsPage";
import { IncomePage } from "./pages/IncomePage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MarketPage } from "./pages/MarketPage";
import { ModulePlaceholderPage } from "./pages/ModulePlaceholderPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { OnboardingPage } from "./pages/OnboardingPage";
import { ProfileSettingsPage } from "./pages/ProfileSettingsPage";
import { RegisterPage } from "./pages/RegisterPage";
import { SoilPage } from "./pages/SoilPage";
import { WeatherPage } from "./pages/WeatherPage";

export function App() {
  return (
    <Routes>
      {/* Public Landing Page */}
      <Route element={<PublicLayout />}>
        <Route path="/" element={<LandingPage />} />

        {/* Redirect already authenticated users away from Login & Register */}
        <Route element={<PublicOnlyRoute />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>
      </Route>

      {/* Protected Onboarding (requires authentication, does not require completed onboarding yet) */}
      <Route element={<ProtectedRoute requireOnboarding={false} />}>
        <Route path="/onboarding" element={<OnboardingPage />} />
      </Route>

      {/* Protected Workspace Routes (requires authentication + completed onboarding) */}
      <Route element={<ProtectedRoute requireOnboarding={true} />}>
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<DashboardPage />} />

          {/* Farm Management */}
          <Route path="/farms" element={<FarmsPage />} />
          <Route path="/farms/:farmId" element={<FarmDetailPage />} />
          <Route path="/crop-planner" element={<CropPlannerPage />} />

          {/* Intelligence */}
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/weather" element={<WeatherPage />} />
          <Route path="/market" element={<MarketPage />} />
          <Route path="/soil" element={<SoilPage />} />
          <Route path="/crop-doctor" element={<CropDoctorPage />} />

          {/* Finance */}
          <Route path="/finance" element={<FarmFinancePage />} />
          <Route path="/finance/expenses" element={<ExpensesPage />} />
          <Route path="/finance/income" element={<IncomePage />} />
          <Route
            path="/reports"
            element={
              <ModulePlaceholderPage
                title="Farm Reports"
                description="Seasonal crop yield, input expenditure, and financial summary reports."
              />
            }
          />

          {/* Other Services */}
          <Route path="/notifications" element={<NotificationsPage />} />
          <Route
            path="/schemes"
            element={
              <ModulePlaceholderPage
                title="Government Schemes"
                description="Karnataka & Central agricultural schemes, eligibility checks, and RSK application guides."
              />
            }
          />
          <Route
            path="/experts"
            element={
              <ModulePlaceholderPage
                title="Expert Connect"
                description="Schedule consultations with Krishi Vigyan Kendra (KVK) specialists and agronomists."
              />
            }
          />
          <Route path="/settings" element={<ProfileSettingsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default App;
