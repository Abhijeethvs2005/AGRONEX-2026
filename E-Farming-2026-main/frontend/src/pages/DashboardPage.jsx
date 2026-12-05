import {
  AlertTriangle,
  ArrowRight,
  Bell,
  Bot,
  CalendarClock,
  CloudSun,
  FileSpreadsheet,
  Landmark,
  LandPlot,
  MapPin,
  Microscope,
  Receipt,
  RefreshCw,
  Sprout,
  Stethoscope,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AgriLoader,
  AnimatedNumber,
  MotionPage,
  RevealSection,
  TiltCard,
} from "../components/motion/MotionPrimitives";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useDashboardData } from "../hooks/useDashboardData";
import { formatInr } from "../utils/formatters";

function SectionCard({ title, subtitle, action, children, className = "" }) {
  return (
    <section
      className={`rounded-2xl border border-border-subtle bg-white p-5 sm:p-6 shadow-[var(--shadow-card)] ${className}`}
    >
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="font-display text-base font-bold text-forest-950">{title}</h2>
          {subtitle && <p className="text-xs text-slate-500">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

const QUICK_ACTIONS = [
  {
    to: "/crop-doctor",
    icon: Microscope,
    title: "AI Crop Doctor",
    desc: "Scan leaves & diagnose symptoms",
    accent: "bg-agri-50 text-agri-700",
  },
  {
    to: "/weather",
    icon: CloudSun,
    title: "Weather Intelligence",
    desc: "Taluk forecast & field alerts",
    accent: "bg-sky-50 text-sky-700",
  },
  {
    to: "/market",
    icon: TrendingUp,
    title: "Mandi Prices",
    desc: "Live APMC commodity rates",
    accent: "bg-earth-100 text-earth-700",
  },
  {
    to: "/reports",
    icon: FileSpreadsheet,
    title: "Farm Reports",
    desc: "Export PDF & CSV P&L reports",
    accent: "bg-sage-100 text-forest-900",
  },
  {
    to: "/experts",
    icon: Stethoscope,
    title: "Expert Connect",
    desc: "Consult verified agronomists",
    accent: "bg-agri-50 text-forest-800",
  },
  {
    to: "/schemes",
    icon: Landmark,
    title: "Funds & Schemes",
    desc: "Karnataka & Central subsidies",
    accent: "bg-earth-100 text-earth-700",
  },
];

export function DashboardPage() {
  const { profile, user } = useAuth();
  const { data, loading, error, retry } = useDashboardData();

  const farmerName = profile?.full_name || user?.email?.split("@")[0] || "Farmer";
  const regionLabel = [profile?.taluk, profile?.district, profile?.state || "Karnataka"]
    .filter(Boolean)
    .join(", ");

  const buildRecommendations = () => {
    if (!data) return [];
    const recs = [];
    if (data.weather?.rainfall_mm > 0) {
      recs.push({
        title: "Rainfall Advisory",
        detail: `Rainfall (${data.weather.rainfall_mm} mm) reported at ${data.weather.location?.label || "your farm"}. Pause foliar spraying until foliage dries.`,
        to: "/weather",
      });
    }
    if (Number(data.finance?.pending_receivables_inr || 0) > 0) {
      recs.push({
        title: "Pending Crop Receivables",
        detail: `${formatInr(Number(data.finance.pending_receivables_inr))} in recorded crop sales awaits settlement in Income Management.`,
        to: "/finance/income",
      });
    }
    if (data.upcomingActivities?.length > 0) {
      const nextTask = data.upcomingActivities[0];
      recs.push({
        title: "Next Scheduled Field Activity",
        detail: `${nextTask.title} (${nextTask.activity_type}) due on ${nextTask.scheduled_date}.`,
        to: "/crop-planner",
      });
    }
    if (recs.length === 0 && data.activeCrops?.length > 0) {
      recs.push({
        title: "Routine Field Scouting",
        detail: `Inspect ${data.activeCrops[0].crop_name} lower foliage and log expenses or mandi checks to keep farm telemetry up to date.`,
        to: "/crop-doctor",
      });
    }
    return recs;
  };

  const recommendations = buildRecommendations();

  return (
    <MotionPage className="space-y-6">
      {/* Personalized Agricultural Hero Banner */}
      <section className="relative overflow-hidden rounded-3xl border border-forest-800/20 bg-gradient-to-br from-forest-950 via-forest-900 to-forest-800 p-6 text-white shadow-[var(--shadow-card-hover)] sm:p-8 animate-aurora">
        {/* Subtle Botanical Contour Decoration */}
        <svg
          aria-hidden="true"
          viewBox="0 0 360 180"
          className="pointer-events-none absolute -right-8 -top-6 h-52 w-80 opacity-15 animate-float-slow"
          fill="none"
        >
          <path
            d="M30 160C110 110 210 100 340 155M10 120C105 68 220 62 350 118M55 82C135 42 230 38 330 82"
            stroke="#5BC284"
            strokeWidth="2.5"
            strokeLinecap="round"
          />
          <path
            d="M270 28C242 48 232 76 234 102C236 118 252 128 272 128C292 128 308 114 310 92C312 68 298 44 270 28Z"
            fill="#5BC284"
            fillOpacity="0.35"
          />
        </svg>

        <div className="relative z-10 flex flex-col justify-between gap-5 lg:flex-row lg:items-center">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-agri-400/30 bg-white/10 px-3 py-1 text-[11px] font-semibold text-agri-200">
              <MapPin className="h-3.5 w-3.5 text-agri-400" />
              <span>{regionLabel || "Karnataka Agro Workspace"}</span>
            </div>
            <h2 className="mt-3 font-display text-2xl font-extrabold tracking-tight sm:text-3xl">
              Namaskara, {farmerName}
            </h2>
            <p className="mt-1.5 text-xs leading-relaxed text-emerald-100/85 sm:text-sm">
              Your live agricultural command center connecting parcel records, taluk weather,
              APMC mandi prices, and farm finance in one calm workspace.
            </p>
          </div>

          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/assistant"
              className="inline-flex items-center gap-2 rounded-xl bg-agri-500 px-4 py-2.5 text-xs font-bold text-forest-950 shadow transition hover:bg-agri-400"
            >
              <Bot className="h-4 w-4" />
              <span>Ask AI Assistant</span>
            </Link>
            <Link
              to="/crop-doctor"
              className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-4 py-2.5 text-xs font-semibold text-white backdrop-blur transition hover:bg-white/20"
            >
              <Microscope className="h-4 w-4" />
              <span>Scan Crop Leaf</span>
            </Link>
          </div>
        </div>
      </section>

      {loading && <AgriLoader label="Loading live farm telemetry, weather, and finance..." />}

      {!loading && error && (
        <div className="rounded-2xl border border-rose-200 bg-white p-8 text-center shadow-[var(--shadow-card)]">
          <AlertTriangle className="mx-auto h-10 w-10 text-rose-600" />
          <h2 className="mt-3 font-display text-lg font-bold text-slate-900">
            Unable to Load Dashboard Data
          </h2>
          <p className="mt-1 text-sm text-slate-600">{error}</p>
          <button
            type="button"
            onClick={retry}
            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-forest-800"
          >
            <RefreshCw className="h-4 w-4" />
            <span>Retry</span>
          </button>
        </div>
      )}

      {!loading && !error && data && data.farms.length === 0 && (
        <div className="rounded-2xl border border-border-subtle bg-white p-10 text-center shadow-[var(--shadow-card)]">
          <Sprout className="mx-auto h-10 w-10 text-agri-600" />
          <h2 className="mt-3 font-display text-lg font-bold text-forest-950">
            No Farm Parcels Registered Yet
          </h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
            Add your first land parcel and active crop cycle to unlock taluk-level weather
            advisories, crop planner schedules, and INR financial analytics.
          </p>
          <Link
            to="/farms"
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-agri-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-agri-700"
          >
            <span>Register Your First Farm</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      )}

      {!loading && !error && data && data.farms.length > 0 && (
        <div className="space-y-6">
          {/* 3D Tilt KPI Cards Row */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Link to="/farms" className="block">
              <TiltCard className="h-full p-5 transition-colors hover:border-agri-300">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Registered Land
                  </span>
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
                    <LandPlot className="h-4 w-4" />
                  </span>
                </div>
                <p className="mt-2.5 font-display text-2xl font-extrabold text-forest-950">
                  <AnimatedNumber
                    value={data.summary.totalLandAcres}
                    formatter={(v) => `${v.toFixed(1)} Acres`}
                  />
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Across {data.summary.plotCount} farm parcel(s)
                </p>
              </TiltCard>
            </Link>

            <Link to="/crop-planner" className="block">
              <TiltCard className="h-full p-5 transition-colors hover:border-agri-300">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Active Crops
                  </span>
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-sage-100 text-forest-800">
                    <Sprout className="h-4 w-4" />
                  </span>
                </div>
                <p className="mt-2.5 font-display text-2xl font-extrabold text-forest-950">
                  <AnimatedNumber value={data.summary.activeCropsCount} /> Active
                </p>
                <p className="mt-1 truncate text-xs text-slate-500">
                  {data.summary.activeCropNames.length > 0
                    ? data.summary.activeCropNames.join(" • ")
                    : "No active crops planted yet"}
                </p>
              </TiltCard>
            </Link>

            <Link to="/weather" className="block">
              <TiltCard className="h-full p-5 transition-colors hover:border-sky-300">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Live Weather
                  </span>
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-700">
                    <CloudSun className="h-4 w-4" />
                  </span>
                </div>
                {data.weather ? (
                  <>
                    <p className="mt-2.5 font-display text-2xl font-extrabold text-forest-950">
                      {data.weather.temperature_c ?? "—"}&deg;C &middot;{" "}
                      <span className="text-lg font-bold">{data.weather.condition}</span>
                    </p>
                    <p className="mt-1 truncate text-xs text-slate-500">
                      {data.weather.location?.label} &bull; {data.weather.humidity_pct ?? "—"}% RH
                    </p>
                  </>
                ) : (
                  <>
                    <p className="mt-2.5 font-display text-lg font-bold text-slate-700">
                      Unavailable
                    </p>
                    <p className="mt-1 truncate text-xs text-slate-500">
                      {data.weatherError || "Open Weather Intelligence to check"}
                    </p>
                  </>
                )}
              </TiltCard>
            </Link>

            <Link to="/finance" className="block">
              <TiltCard className="h-full p-5 transition-colors hover:border-agri-300">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                    Net Operating P&amp;L
                  </span>
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-earth-100 text-earth-700">
                    <Wallet className="h-4 w-4" />
                  </span>
                </div>
                <p className="mt-2.5 font-display text-2xl font-extrabold text-forest-950">
                  <AnimatedNumber
                    value={Number(data.finance?.net_profit_loss_inr || 0)}
                    formatter={(v) => formatInr(v)}
                  />
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Income {formatInr(Number(data.finance?.total_income_inr || 0))} &bull; Spent{" "}
                  {formatInr(Number(data.finance?.total_expenses_inr || 0))}
                </p>
              </TiltCard>
            </Link>
          </div>

          {/* Quick Action Shortcut Grid */}
          <RevealSection>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
              {QUICK_ACTIONS.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className="group flex items-start gap-3 rounded-2xl border border-border-subtle bg-white p-3.5 shadow-[var(--shadow-card)] transition hover:-translate-y-0.5 hover:border-agri-300 hover:shadow-[var(--shadow-card-hover)]"
                  >
                    <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${item.accent}`}>
                      <Icon className="h-4 w-4 transition-transform group-hover:scale-110" />
                    </span>
                    <div className="min-w-0">
                      <p className="truncate text-xs font-bold text-forest-950">{item.title}</p>
                      <p className="mt-0.5 truncate text-[11px] text-slate-500">{item.desc}</p>
                    </div>
                  </Link>
                );
              })}
            </div>
          </RevealSection>

          {/* Middle Grid: Crop Cycles + Farming Recommendations + Upcoming Activities */}
          <RevealSection className="grid gap-6 lg:grid-cols-12">
            <SectionCard
              title="Active Crop Cycles"
              subtitle="Registered crop parcels across your farms"
              action={
                <Link to="/crop-planner" className="text-xs font-semibold text-agri-700 hover:underline">
                  Open Planner
                </Link>
              }
              className="lg:col-span-5"
            >
              {data.crops.length === 0 ? (
                <div className="rounded-xl border border-dashed border-border-subtle p-6 text-center text-xs text-slate-500">
                  No crops planted yet. Add a crop cycle inside{" "}
                  <Link to="/farms" className="font-semibold text-agri-700 hover:underline">
                    My Farms
                  </Link>
                  .
                </div>
              ) : (
                <div className="space-y-2.5">
                  {data.crops.slice(0, 5).map((crop) => (
                    <div
                      key={crop.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border-subtle bg-surface-canvas p-3"
                    >
                      <div>
                        <p className="text-xs font-bold text-forest-950">
                          {crop.crop_name}
                          {crop.variety ? ` (${crop.variety})` : ""}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          {crop.season} &bull; {crop.planted_area_acres} Acres &bull; {crop.growth_stage}
                        </p>
                      </div>
                      <StatusBadge
                        label={crop.status}
                        tone={crop.status === "active" ? "success" : "neutral"}
                      />
                    </div>
                  ))}
                </div>
              )}
            </SectionCard>

            <SectionCard
              title="Upcoming Farming Activities"
              subtitle="Scheduled tasks from Crop Planner"
              action={<CalendarClock className="h-4 w-4 text-agri-700" />}
              className="lg:col-span-4"
            >
              {data.upcomingActivities.length === 0 ? (
                <div className="rounded-xl border border-dashed border-border-subtle p-6 text-center text-xs text-slate-500">
                  No scheduled tasks. Plan field activities in{" "}
                  <Link to="/crop-planner" className="font-semibold text-agri-700 hover:underline">
                    Crop Planner
                  </Link>
                  .
                </div>
              ) : (
                <div className="space-y-2.5">
                  {data.upcomingActivities.map((activity) => (
                    <div
                      key={activity.id}
                      className="flex items-start justify-between gap-2 rounded-xl border border-border-subtle bg-surface-canvas p-3"
                    >
                      <div>
                        <p className="text-xs font-semibold text-forest-950">{activity.title}</p>
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          {activity.activity_type} &bull; Due {activity.scheduled_date}
                        </p>
                      </div>
                      <StatusBadge label={activity.status} tone="neutral" />
                    </div>
                  ))}
                </div>
              )}
            </SectionCard>

            <SectionCard
              title="Field Recommendations"
              subtitle="Derived from live farm telemetry"
              action={<Sprout className="h-4 w-4 text-agri-700" />}
              className="lg:col-span-3"
            >
              {recommendations.length === 0 ? (
                <p className="text-xs text-slate-500">
                  Register crops or record transactions to surface farm-specific advisories.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {recommendations.map((rec, idx) => (
                    <Link
                      key={idx}
                      to={rec.to}
                      className="block rounded-xl border border-agri-200/70 bg-agri-50/70 p-3 text-xs transition hover:bg-agri-100/70"
                    >
                      <p className="font-bold text-forest-950">{rec.title}</p>
                      <p className="mt-1 leading-relaxed text-slate-700">{rec.detail}</p>
                    </Link>
                  ))}
                </div>
              )}
            </SectionCard>
          </RevealSection>

          {/* Bottom Grid: Market Snapshot, Finance Overview & Chart, Alerts */}
          <RevealSection className="grid gap-6 lg:grid-cols-12">
            <SectionCard
              title="Mandi Prices Overview"
              subtitle={
                data.market?.data_mode === "live_official"
                  ? "Live Agmarknet / data.gov.in APMC rates"
                  : data.market?.data_mode === "stored_historical"
                    ? "Stored Karnataka historical mandi records"
                    : "Official feed status"
              }
              action={
                <Link to="/market" className="text-xs font-semibold text-agri-700 hover:underline">
                  All Mandis
                </Link>
              }
              className="lg:col-span-4"
            >
              {data.market?.items?.length > 0 ? (
                <div className="space-y-2.5">
                  {data.market.items.slice(0, 4).map((item, idx) => (
                    <div
                      key={`${item.mandi_name}-${item.commodity}-${idx}`}
                      className="flex items-center justify-between rounded-xl border border-border-subtle bg-surface-canvas p-3 text-xs"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-semibold text-forest-950">
                          {item.commodity} &mdash; {item.mandi_name}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          {item.price_date} &bull; {item.variety}
                        </p>
                      </div>
                      <span className="shrink-0 font-display text-sm font-bold text-forest-950 tabular-nums">
                        {formatInr(item.modal_price_inr)}/{item.unit}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded-xl border border-dashed border-border-subtle p-5 text-xs text-slate-500">
                  Live mandi prices are currently unavailable for your default filter. Open{" "}
                  <Link to="/market" className="font-semibold text-agri-700 hover:underline">
                    Mandi Prices
                  </Link>{" "}
                  to search markets.
                </div>
              )}
            </SectionCard>

            <SectionCard
              title="Farm Finance & Spend"
              subtitle={`Cash Received ${formatInr(Number(data.finance?.received_income_inr || 0))} • Pending ${formatInr(Number(data.finance?.pending_receivables_inr || 0))}`}
              action={<Receipt className="h-4 w-4 text-agri-700" />}
              className="lg:col-span-4"
            >
              {data.recentExpenses.length === 0 ? (
                <div className="rounded-xl border border-dashed border-border-subtle p-5 text-center text-xs text-slate-500">
                  No expenses logged yet.{" "}
                  <Link to="/finance/expenses" className="font-semibold text-agri-700 hover:underline">
                    Add Expense
                  </Link>
                </div>
              ) : (
                <>
                  <ul className="divide-y divide-border-subtle">
                    {data.recentExpenses.slice(0, 4).map((exp) => (
                      <li
                        key={exp.id}
                        className="flex items-center justify-between gap-3 py-2 first:pt-0 last:pb-0"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-xs font-semibold text-forest-950">
                            {exp.title || exp.description}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            {exp.category} &bull; {exp.expense_date}
                          </p>
                        </div>
                        <span className="shrink-0 font-display text-xs font-bold text-slate-900 tabular-nums">
                          {formatInr(Number(exp.amount_inr))}
                        </span>
                      </li>
                    ))}
                  </ul>
                  {data.finance?.expenses_by_category?.length > 0 && (
                    <div className="mt-4 h-32 w-full">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart
                          data={data.finance.expenses_by_category.map((b) => ({
                            name: b.label,
                            amount: Number(b.amount_inr),
                          }))}
                          margin={{ top: 6, right: 6, left: -18, bottom: 0 }}
                        >
                          <CartesianGrid strokeDasharray="3 3" stroke="#e4dfd3" />
                          <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                          <YAxis tick={{ fontSize: 10 }} />
                          <Tooltip formatter={(v) => formatInr(v)} />
                          <Bar dataKey="amount" fill="#184932" radius={[5, 5, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </>
              )}
            </SectionCard>

            <SectionCard
              title="Farming Alerts & Reminders"
              subtitle={`${data.unreadNotifications} unread notification(s)`}
              action={
                <Link
                  to="/notifications"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-agri-700 hover:underline"
                >
                  <Bell className="h-3.5 w-3.5" />
                  <span>View All</span>
                </Link>
              }
              className="lg:col-span-4"
            >
              {data.notifications.length === 0 ? (
                <div className="rounded-xl border border-dashed border-border-subtle p-5 text-center text-xs text-slate-500">
                  All clear &mdash; no active farming alerts.
                </div>
              ) : (
                <div className="space-y-2.5">
                  {data.notifications.map((notif) => (
                    <div
                      key={notif.id}
                      className="rounded-xl border border-border-subtle bg-surface-canvas p-3"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <StatusBadge
                          label={notif.severity}
                          tone={
                            notif.severity === "alert"
                              ? "error"
                              : notif.severity === "warning"
                                ? "warning"
                                : "neutral"
                          }
                        />
                        <span className="text-[11px] uppercase text-slate-400">
                          {notif.category}
                        </span>
                      </div>
                      <p className="mt-1.5 text-xs font-semibold text-forest-950">{notif.title}</p>
                      <p className="mt-0.5 line-clamp-2 text-xs text-slate-600">{notif.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </SectionCard>
          </RevealSection>
        </div>
      )}
    </MotionPage>
  );
}
