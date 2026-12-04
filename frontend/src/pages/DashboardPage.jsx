import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowRight,
  Bell,
  Bot,
  CalendarClock,
  CloudSun,
  LandPlot,
  Receipt,
  RefreshCw,
  Sprout,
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
import { StatusBadge } from "../components/StatusBadge";
import { useDashboardData } from "../hooks/useDashboardData";
import { formatInr } from "../utils/formatters";

function Card({ title, subtitle, action, children, className = "" }) {
  return (
    <section
      className={`rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] ${className}`}
    >
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="font-display text-base font-bold text-forest-950">
            {title}
          </h2>
          {subtitle && <p className="text-xs text-slate-500">{subtitle}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  );
}

function DashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="h-32 rounded-2xl bg-surface-muted" />
        <div className="h-32 rounded-2xl bg-surface-muted" />
        <div className="h-32 rounded-2xl bg-surface-muted" />
        <div className="h-32 rounded-2xl bg-surface-muted" />
      </div>
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="h-72 rounded-2xl bg-surface-muted lg:col-span-7" />
        <div className="h-72 rounded-2xl bg-surface-muted lg:col-span-5" />
      </div>
    </div>
  );
}

export function DashboardPage() {
  const { data, loading, error, retry } = useDashboardData();

  return (
    <div className="space-y-6">
      {loading && <DashboardSkeleton />}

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
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-forest-800"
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
            Add your first land parcel and active crop cycle to unlock live
            weather advisories, crop planner schedules, and INR financial analytics.
          </p>
          <Link
            to="/farms"
            className="mt-5 inline-flex items-center gap-2 rounded-lg bg-agri-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-agri-700"
          >
            <span>Register Your First Farm</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      )}

      {!loading && !error && data && data.farms.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25 }}
          className="space-y-6"
        >
          {/* Top KPI Row */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Link
              to="/farms"
              className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] transition hover:border-agri-300"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Total Land Area
                </span>
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
                  <LandPlot className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {data.summary.totalLandAcres} Acres
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {data.summary.plotCount} registered farm parcel(s)
              </p>
            </Link>

            <Link
              to="/crop-planner"
              className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] transition hover:border-agri-300"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Active Crops
                </span>
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
                  <Sprout className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {data.summary.activeCropsCount} Active
              </p>
              <p className="mt-1 truncate text-xs text-slate-500">
                {data.summary.activeCropNames.length > 0
                  ? data.summary.activeCropNames.join(" • ")
                  : "No active crops planted yet"}
              </p>
            </Link>

            <Link
              to="/weather"
              className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] transition hover:border-sky-300"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Live Weather
                </span>
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-sky-50 text-sky-700">
                  <CloudSun className="h-4 w-4" />
                </span>
              </div>
              {data.weather ? (
                <>
                  <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                    {data.weather.temperature_c ?? "—"}&deg;C &middot;{" "}
                    {data.weather.condition}
                  </p>
                  <p className="mt-1 truncate text-xs text-slate-500">
                    {data.weather.location?.label} &bull; Humidity{" "}
                    {data.weather.humidity_pct ?? "—"}%
                  </p>
                </>
              ) : (
                <>
                  <p className="mt-2 font-display text-lg font-bold text-slate-700">
                    Unavailable
                  </p>
                  <p className="mt-1 truncate text-xs text-slate-500">
                    {data.weatherError || "Open Weather Intelligence to inspect forecast"}
                  </p>
                </>
              )}
            </Link>

            <Link
              to="/finance"
              className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] transition hover:border-agri-300"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Net Profit / Loss
                </span>
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                  <Wallet className="h-4 w-4" />
                </span>
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {formatInr(data.finance?.net_profit_loss_inr || 0)}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Actual Income {formatInr(data.finance?.total_income_inr || 0)} &bull; Expenses{" "}
                {formatInr(data.finance?.total_expenses_inr || 0)}
              </p>
            </Link>
          </div>

          {/* Quick Actions Banner */}
          <section className="flex flex-col justify-between gap-4 rounded-2xl border border-forest-800/20 bg-gradient-to-r from-forest-900 to-forest-800 p-5 text-white shadow-[var(--shadow-card)] sm:flex-row sm:items-center sm:p-6">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-agri-300">
                AGRONEX Command Workspace
              </p>
              <h2 className="mt-1 font-display text-lg font-bold">
                Ask the Karnataka AI Farming Assistant or Scan Leaf Health
              </h2>
              <p className="mt-0.5 text-xs text-emerald-100/80">
                Grounded in your saved farms, crops, soil records, and verified ICAR/UAS publications.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link
                to="/assistant"
                className="inline-flex items-center gap-1.5 rounded-xl bg-agri-600 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-agri-500"
              >
                <Bot className="h-4 w-4" />
                <span>AI Assistant</span>
              </Link>
              <Link
                to="/crop-doctor"
                className="inline-flex items-center gap-1.5 rounded-xl bg-white/10 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-white/20"
              >
                <span>Crop Doctor</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </section>

          {/* Middle Grid: Registered Crops + Upcoming Activities */}
          <div className="grid gap-6 lg:grid-cols-12">
            <Card
              title="Active Crop Cycles"
              subtitle="Live records from your registered farm parcels"
              action={
                <Link
                  to="/crop-planner"
                  className="text-xs font-semibold text-agri-700 hover:underline"
                >
                  Open Planner
                </Link>
              }
              className="lg:col-span-7"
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
                <div className="space-y-3">
                  {data.crops.slice(0, 5).map((crop) => (
                    <div
                      key={crop.id}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border-subtle bg-surface-canvas p-3.5"
                    >
                      <div>
                        <p className="text-sm font-semibold text-forest-950">
                          {crop.crop_name}
                          {crop.variety ? ` (${crop.variety})` : ""}
                        </p>
                        <p className="text-xs text-slate-500">
                          {crop.season} &bull; {crop.planted_area_acres} Acres &bull; Stage:{" "}
                          {crop.growth_stage}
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
            </Card>

            <Card
              title="Upcoming Crop Activities"
              subtitle="Scheduled & in-progress tasks from Crop Planner"
              action={<CalendarClock className="h-4 w-4 text-agri-700" />}
              className="lg:col-span-5"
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
                <div className="space-y-3">
                  {data.upcomingActivities.map((activity) => (
                    <div
                      key={activity.id}
                      className="flex items-start justify-between gap-3 rounded-xl border border-border-subtle bg-surface-canvas p-3.5"
                    >
                      <div>
                        <p className="text-sm font-semibold text-forest-950">
                          {activity.title}
                        </p>
                        <p className="mt-0.5 text-xs text-slate-500">
                          {activity.activity_type} &bull; Due {activity.scheduled_date}
                        </p>
                      </div>
                      <StatusBadge label={activity.status} tone="neutral" />
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>

          {/* Bottom Grid: Market Snapshot, Recent Expenses, Notifications */}
          <div className="grid gap-6 lg:grid-cols-12">
            <Card
              title="Market Intelligence"
              subtitle={
                data.market?.data_mode === "live_official"
                  ? "Live Agmarknet / data.gov.in APMC rates"
                  : data.market?.data_mode === "stored_historical"
                    ? "Stored Karnataka historical mandi records"
                    : "Official feed status"
              }
              action={<TrendingUp className="h-4 w-4 text-agri-700" />}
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
                          {item.commodity} — {item.mandi_name}
                        </p>
                        <p className="text-slate-500">
                          {item.price_date} &bull; {item.variety}
                        </p>
                      </div>
                      <span className="shrink-0 font-display text-sm font-bold text-forest-950">
                        {formatInr(item.modal_price_inr)}/{item.unit}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="rounded-xl border border-dashed border-border-subtle p-5 text-xs text-slate-500">
                  Live APMC market prices require `MANDI_API_KEY` on the backend. Open{" "}
                  <Link to="/market" className="font-semibold text-agri-700 hover:underline">
                    Market Intelligence
                  </Link>{" "}
                  for options or demonstration mode.
                </div>
              )}
            </Card>

            <Card
              title="Recent Expenses"
              subtitle="Recorded actual INR farm ledger"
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
                    {data.recentExpenses.map((exp) => (
                      <li
                        key={exp.id}
                        className="flex items-center justify-between gap-3 py-2 first:pt-0 last:pb-0"
                      >
                        <div className="min-w-0">
                          <p className="truncate text-xs font-semibold text-forest-950">
                            {exp.description}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            {exp.category} &bull; {exp.expense_date}
                          </p>
                        </div>
                        <span className="shrink-0 font-display text-xs font-bold text-slate-900">
                          {formatInr(exp.amount_inr)}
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
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                          <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                          <YAxis tick={{ fontSize: 10 }} />
                          <Tooltip formatter={(v) => formatInr(v)} />
                          <Bar dataKey="amount" fill="#174431" radius={[5, 5, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  )}
                </>
              )}
            </Card>

            <Card
              title="Notifications & Reminders"
              subtitle={`${data.unreadNotifications} unread alert(s)`}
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
                  You&apos;re all caught up.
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
                      <p className="mt-1.5 text-xs font-semibold text-forest-950">
                        {notif.title}
                      </p>
                      <p className="mt-0.5 line-clamp-2 text-xs text-slate-600">
                        {notif.message}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </motion.div>
      )}
    </div>
  );
}
