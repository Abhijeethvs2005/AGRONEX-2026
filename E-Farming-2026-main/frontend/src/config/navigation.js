import {
  Award,
  BarChart3,
  Bell,
  Bot,
  CalendarDays,
  CloudSun,
  FileSpreadsheet,
  Landmark,
  LayoutDashboard,
  Microscope,
  Receipt,
  Settings,
  Sprout,
  Stethoscope,
  TrendingUp,
  Wallet,
} from "lucide-react";

/**
 * Sidebar navigation groups and full platform route metadata.
 */
export const SIDEBAR_NAV_GROUPS = [
  {
    id: "overview",
    label: "Overview",
    labelKey: "nav.group.overview",
    items: [
      {
        title: "Dashboard",
        titleKey: "nav.dashboard",
        path: "/dashboard",
        icon: LayoutDashboard,
        implemented: true,
      },
      {
        title: "AI Crop Doctor",
        titleKey: "nav.cropDoctor",
        path: "/crop-doctor",
        icon: Microscope,
        implemented: true,
      },
      {
        title: "Weather Intelligence",
        titleKey: "nav.weather",
        path: "/weather",
        icon: CloudSun,
        implemented: true,
      },
      {
        title: "Mandi Prices",
        titleKey: "nav.market",
        path: "/market",
        icon: TrendingUp,
        implemented: true,
      },
    ],
  },
  {
    id: "finance",
    label: "Finance & Reports",
    labelKey: "nav.group.finance",
    items: [
      {
        title: "Farm Finance",
        titleKey: "nav.finance",
        path: "/finance",
        icon: Wallet,
        implemented: true,
      },
      {
        title: "Expense Management",
        titleKey: "nav.expenses",
        path: "/finance/expenses",
        icon: Receipt,
        implemented: true,
      },
      {
        title: "Income Management",
        titleKey: "nav.income",
        path: "/finance/income",
        icon: BarChart3,
        implemented: true,
      },
      {
        title: "Farm Reports",
        titleKey: "nav.reports",
        path: "/reports",
        icon: FileSpreadsheet,
        implemented: true,
      },
    ],
  },
  {
    id: "services",
    label: "Advisory & Services",
    labelKey: "nav.group.other-services",
    items: [
      {
        title: "Expert Connect",
        titleKey: "nav.experts",
        path: "/experts",
        icon: Stethoscope,
        implemented: true,
      },
      {
        title: "Funds & Schemes",
        titleKey: "nav.schemes",
        path: "/schemes",
        icon: Landmark,
        implemented: true,
      },
      {
        title: "AI Farming Assistant",
        titleKey: "nav.assistant",
        path: "/assistant",
        icon: Bot,
        implemented: true,
      },
    ],
  },
  {
    id: "farm-ops",
    label: "Farm Operations",
    labelKey: "nav.group.farm-management",
    items: [
      {
        title: "My Farms",
        titleKey: "nav.farms",
        path: "/farms",
        icon: Sprout,
        implemented: true,
      },
      {
        title: "Crop Planner",
        titleKey: "nav.cropPlanner",
        path: "/crop-planner",
        icon: CalendarDays,
        implemented: true,
      },
      {
        title: "Notifications",
        titleKey: "nav.notifications",
        path: "/notifications",
        icon: Bell,
        implemented: true,
      },
      {
        title: "Profile & Settings",
        titleKey: "nav.settings",
        path: "/settings",
        icon: Settings,
        implemented: true,
      },
    ],
  },
];

export const PAGE_METADATA = {
  "/dashboard": {
    title: "Agricultural Command Center",
    subtitle: "Live overview of your land parcels, weather, mandi prices, and farm finances",
  },
  "/farms": {
    title: "My Farms",
    subtitle: "Manage Karnataka land parcels, irrigation sources, and registered fields",
  },
  "/crop-planner": {
    title: "Crop Planner",
    subtitle: "Lifecycle timeline, seasonal calendar, and field activity management",
  },
  "/assistant": {
    title: "AI Farming Assistant",
    subtitle: "Multilingual & voice-enabled Karnataka agronomy advisor with verified citations",
  },
  "/weather": {
    title: "Weather Intelligence",
    subtitle: "Taluk-level live conditions, 7-day forecasts, and field alerts",
  },
  "/market": {
    title: "Mandi Prices",
    subtitle: "Official Karnataka APMC market rates, comparisons, and historical trends",
  },
  "/crop-doctor": {
    title: "AI Crop Doctor",
    subtitle: "Visual leaf & crop health screening with symptom-based agricultural guidance",
  },
  "/finance": {
    title: "Farm Finance",
    subtitle: "Cashflow overview, crop profitability, receivables, and separate credit tracking",
  },
  "/finance/expenses": {
    title: "Expense Management",
    subtitle: "Track categorized seed, fertilizer, labour, fuel, and farm spending",
  },
  "/finance/income": {
    title: "Income Management",
    subtitle: "Record harvest sales, mandi receipts, and pending vs received payments",
  },
  "/reports": {
    title: "Farm Reports",
    subtitle: "Downloadable PDF & CSV financial, seasonal, and crop profitability reports",
  },
  "/notifications": {
    title: "Notifications",
    subtitle: "Weather warnings, field task reminders, and farm updates",
  },
  "/schemes": {
    title: "Funds & Schemes",
    subtitle: "Karnataka & Central farmer subsidies, eligibility check, and application guides",
  },
  "/experts": {
    title: "Expert Connect",
    subtitle: "Verified agricultural specialists and private farm consultation tracking",
  },
  "/settings": {
    title: "Profile & Settings",
    subtitle: "Manage farmer profile, regional language preference, and farm context",
  },
};
