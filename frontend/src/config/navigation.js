import {
  Award,
  BarChart3,
  Bell,
  Bot,
  CalendarDays,
  CloudSun,
  FileSpreadsheet,
  LayoutDashboard,
  Layers,
  Microscope,
  Receipt,
  Settings,
  Sprout,
  TrendingUp,
  UserCheck,
  Wallet,
} from "lucide-react";

/**
 * Sidebar navigation groups and full platform route metadata.
 */
export const SIDEBAR_NAV_GROUPS = [
  {
    id: "overview",
    label: "Overview",
    items: [
      {
        title: "Dashboard",
        path: "/dashboard",
        icon: LayoutDashboard,
        implemented: true,
      },
    ],
  },
  {
    id: "farm-management",
    label: "Farm Management",
    items: [
      {
        title: "My Farms",
        path: "/farms",
        icon: Sprout,
        implemented: true,
      },
      {
        title: "Crop Planner",
        path: "/crop-planner",
        icon: CalendarDays,
        implemented: true,
      },
    ],
  },
  {
    id: "intelligence",
    label: "Intelligence",
    items: [
      {
        title: "AI Farming Assistant",
        path: "/assistant",
        icon: Bot,
        implemented: true,
      },
      {
        title: "Weather Intelligence",
        path: "/weather",
        icon: CloudSun,
        implemented: true,
      },
      {
        title: "Market Intelligence",
        path: "/market",
        icon: TrendingUp,
        implemented: true,
      },
      {
        title: "Soil Intelligence",
        path: "/soil",
        icon: Layers,
        implemented: true,
      },
      {
        title: "AI Crop Doctor",
        path: "/crop-doctor",
        icon: Microscope,
        implemented: true,
      },
    ],
  },
  {
    id: "finance",
    label: "Finance",
    items: [
      {
        title: "Farm Finance",
        path: "/finance",
        icon: Wallet,
        implemented: true,
      },
      {
        title: "Expense Management",
        path: "/finance/expenses",
        icon: Receipt,
        implemented: true,
      },
      {
        title: "Income Management",
        path: "/finance/income",
        icon: BarChart3,
        implemented: true,
      },
      {
        title: "Farm Reports",
        path: "/reports",
        icon: FileSpreadsheet,
        implemented: false,
      },
    ],
  },
  {
    id: "other-services",
    label: "Other Services",
    items: [
      {
        title: "Notifications",
        path: "/notifications",
        icon: Bell,
        implemented: true,
      },
      {
        title: "Government Schemes",
        path: "/schemes",
        icon: Award,
        implemented: false,
      },
      {
        title: "Expert Connect",
        path: "/experts",
        icon: UserCheck,
        implemented: false,
      },
      {
        title: "Profile & Settings",
        path: "/settings",
        icon: Settings,
        implemented: true,
      },
    ],
  },
];

export const PAGE_METADATA = {
  "/dashboard": {
    title: "Farm Command Dashboard",
    subtitle: "Overview of land, crops, weather, market trends, and farm finances",
  },
  "/farms": {
    title: "My Farms",
    subtitle: "Manage Karnataka land parcels, soil profiles, and irrigation sources",
  },
  "/crop-planner": {
    title: "Crop Planner",
    subtitle: "Lifecycle timeline, seasonal calendar, and field activity management",
  },
  "/assistant": {
    title: "AI Farming Assistant",
    subtitle: "RAG-powered Karnataka agronomy chat with verified citations",
  },
  "/weather": {
    title: "Weather Intelligence",
    subtitle: "Taluk-level current weather, 7-day forecasts, and field alerts",
  },
  "/market": {
    title: "Market Intelligence",
    subtitle: "Karnataka APMC mandi comparisons and historical commodity price trends",
  },
  "/soil": {
    title: "Soil Intelligence",
    subtitle: "NPK health metrics, pH balance, and organic carbon recommendations",
  },
  "/crop-doctor": {
    title: "AI Crop Doctor",
    subtitle: "Leaf image disease classification and integrated pest treatment plans",
  },
  "/finance": {
    title: "Farm Finance",
    subtitle: "Season profitability overview, cashflow, and input ROI",
  },
  "/finance/expenses": {
    title: "Expense Management",
    subtitle: "Track seed, fertilizer, labor, and machinery spending",
  },
  "/finance/income": {
    title: "Income Management",
    subtitle: "Track harvest sales, mandi receipts, and subsidy inflows",
  },
  "/reports": {
    title: "Farm Reports",
    subtitle: "Exportable seasonal crop, yield, and financial summaries",
  },
  "/notifications": {
    title: "Notifications",
    subtitle: "Weather warnings, pest alerts, and scheme deadline reminders",
  },
  "/schemes": {
    title: "Government Schemes",
    subtitle: "Karnataka & Central farmer subsidies, Raitha Samparka Kendra programs",
  },
  "/experts": {
    title: "Expert Connect",
    subtitle: "Connect with agronomists and Krishi Vigyan Kendra specialists",
  },
  "/settings": {
    title: "Profile & Settings",
    subtitle: "Manage farmer profile, Kannada/English preferences, and notifications",
  },
};
