import {
  AlertCircle,
  ArrowRight,
  Info,
  Receipt,
  TrendingDown,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatusBadge } from "../components/StatusBadge";
import { listFarms } from "../services/farmService";
import { fetchFinanceAnalytics } from "../services/financeService";
import { formatInr } from "../utils/formatters";

export function FarmFinancePage() {
  const [farms, setFarms] = useState([]);
  const [farmFilter, setFarmFilter] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, analyticsRes] = await Promise.all([
        listFarms(),
        fetchFinanceAnalytics({
          farm_id: farmFilter || undefined,
          from_date: fromDate || undefined,
          to_date: toDate || undefined,
        }),
      ]);
      setFarms(farmsRes.items || []);
      setAnalytics(analyticsRes);
    } catch (err) {
      setError(err?.message || "Unable to load financial analytics.");
    } finally {
      setLoading(false);
    }
  }, [farmFilter, fromDate, toDate]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const netTone =
    analytics?.profit_status === "profit"
      ? "success"
      : analytics?.profit_status === "loss"
        ? "error"
        : "neutral";

  return (
    <div className="space-y-6">
      {/* Top Filters & Links */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Filter analytics by farm"
            value={farmFilter}
            onChange={(e) => setFarmFilter(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-950"
          >
            <option value="">All Farms</option>
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>
          <input
            type="date"
            aria-label="From date"
            value={fromDate}
            onChange={(e) => setFromDate(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-1.5 text-xs"
          />
          <input
            type="date"
            aria-label="To date"
            value={toDate}
            onChange={(e) => setToDate(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-1.5 text-xs"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to="/finance/expenses"
            className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3.5 py-2 text-xs font-semibold text-forest-900 hover:bg-surface-muted"
          >
            <Receipt className="h-3.5 w-3.5" />
            <span>Manage Expenses</span>
          </Link>
          <Link
            to="/finance/income"
            className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-forest-800"
          >
            <span>Record Income</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </section>

      {analytics?.transparency_note && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-xs text-sky-950">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
          <span>{analytics.transparency_note}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="h-64 animate-pulse rounded-2xl bg-surface-muted" />
      ) : analytics ? (
        <>
          {/* KPI Row */}
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Total Expenses</span>
                <TrendingDown className="h-4 w-4 text-rose-600" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {formatInr(Number(analytics.total_expenses_inr))}
              </p>
              <p className="mt-1 text-xs text-slate-500">Recorded input &amp; labor costs</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Total Actual Income</span>
                <TrendingUp className="h-4 w-4 text-agri-600" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-agri-700">
                {formatInr(Number(analytics.total_income_inr))}
              </p>
              <p className="mt-1 text-xs text-slate-500">Realized crop sales &amp; inflows</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Net Profit / Loss</span>
                <Wallet className="h-4 w-4 text-forest-800" />
              </div>
              <div className="mt-2 flex items-center gap-2.5">
                <p className="font-display text-2xl font-extrabold text-forest-950">
                  {formatInr(Number(analytics.net_profit_loss_inr))}
                </p>
                <StatusBadge label={analytics.profit_status} tone={netTone} />
              </div>
              <p className="mt-1 text-xs text-slate-500">
                Actual income minus actual expenses
              </p>
            </div>
          </div>

          {/* Monthly Financial Trends + Category Expenses */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-7">
              <h2 className="font-display text-base font-bold text-forest-950">
                Monthly Financial Trends (INR)
              </h2>
              {analytics.monthly_trends.length === 0 ? (
                <p className="py-12 text-center text-xs text-slate-500">
                  Record expenses or actual income to view monthly trends.
                </p>
              ) : (
                <div className="mt-4 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={analytics.monthly_trends.map((m) => ({
                        month: m.month,
                        expenses: Number(m.expenses_inr),
                        income: Number(m.income_inr),
                      }))}
                      margin={{ top: 8, right: 8, left: -8, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                      <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(v) => formatInr(v)} />
                      <Legend />
                      <Bar dataKey="income" name="Actual Income" fill="#16a34a" radius={[5, 5, 0, 0]} />
                      <Bar dataKey="expenses" name="Expenses" fill="#dc2626" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>

            <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-5">
              <h2 className="font-display text-base font-bold text-forest-950">
                Expenses by Category
              </h2>
              {analytics.expenses_by_category.length === 0 ? (
                <p className="py-12 text-center text-xs text-slate-500">
                  No expenses recorded yet.
                </p>
              ) : (
                <div className="mt-4 h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={analytics.expenses_by_category.map((c) => ({
                        name: c.label,
                        amount: Number(c.amount_inr),
                      }))}
                      margin={{ top: 8, right: 8, left: -8, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                      <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(v) => formatInr(v)} />
                      <Bar dataKey="amount" name="Expense" fill="#174431" radius={[5, 5, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </section>
          </div>

          {/* Crop-Wise & Farm-Wise Breakdowns */}
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <h3 className="mb-3 font-display text-sm font-bold text-forest-950">
                Crop-wise Expenses
              </h3>
              {analytics.crop_wise_expenses.length === 0 ? (
                <p className="text-xs text-slate-500">No crop expenses recorded.</p>
              ) : (
                <div className="space-y-2.5">
                  {analytics.crop_wise_expenses.map((item) => (
                    <div
                      key={item.key}
                      className="flex items-center justify-between rounded-xl bg-surface-canvas px-3.5 py-2.5 text-xs"
                    >
                      <span className="font-semibold text-forest-950">{item.label}</span>
                      <span className="font-display font-bold text-slate-900">
                        {formatInr(Number(item.amount_inr))} ({item.share_pct}%)
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <h3 className="mb-3 font-display text-sm font-bold text-forest-950">
                Farm-wise Expenses
              </h3>
              {analytics.farm_wise_expenses.length === 0 ? (
                <p className="text-xs text-slate-500">No farm expenses recorded.</p>
              ) : (
                <div className="space-y-2.5">
                  {analytics.farm_wise_expenses.map((item) => (
                    <div
                      key={item.key}
                      className="flex items-center justify-between rounded-xl bg-surface-canvas px-3.5 py-2.5 text-xs"
                    >
                      <span className="font-semibold text-forest-950">{item.label}</span>
                      <span className="font-display font-bold text-slate-900">
                        {formatInr(Number(item.amount_inr))} ({item.share_pct}%)
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </section>
          </div>
        </>
      ) : null}
    </div>
  );
}
