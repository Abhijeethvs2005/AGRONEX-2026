import {
  AlertCircle,
  ArrowRight,
  Banknote,
  CheckCircle2,
  Clock,
  FileSpreadsheet,
  Info,
  Landmark,
  Loader2,
  Plus,
  Receipt,
  Trash2,
  TrendingDown,
  TrendingUp,
  Wallet,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatusBadge } from "../components/StatusBadge";
import { listCrops } from "../services/cropService";
import { listFarms } from "../services/farmService";
import {
  createLoan,
  deleteLoan,
  fetchFinanceAnalytics,
  listLoans,
  recordLoanRepayment,
} from "../services/financeService";
import { formatInr } from "../utils/formatters";

const SEASONS = ["Kharif", "Rabi", "Summer", "Perennial", "Whole Year"];
const PIE_COLORS = ["#174431", "#16a34a", "#0284c7", "#d97706", "#dc2626", "#7c3aed", "#0d9488"];

const EMPTY_LOAN_FORM = {
  farm_id: "",
  lender_name: "",
  loan_purpose: "",
  principal_amount_inr: "",
  interest_rate_pct: "7.0",
  loan_date: new Date().toISOString().slice(0, 10),
  repayment_schedule: "seasonal",
  amount_repaid_inr: "0",
  notes: "",
};

export function FarmFinancePage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);

  // Filters
  const [farmFilter, setFarmFilter] = useState("");
  const [cropFilter, setCropFilter] = useState("");
  const [seasonFilter, setSeasonFilter] = useState("");
  const [monthFilter, setMonthFilter] = useState("");
  const [yearFilter, setYearFilter] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [analytics, setAnalytics] = useState(null);
  const [loansData, setLoansData] = useState({ items: [], summary: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [loanSuccess, setLoanSuccess] = useState("");

  // Loan creation
  const [showLoanForm, setShowLoanForm] = useState(false);
  const [loanForm, setLoanForm] = useState(EMPTY_LOAN_FORM);
  const [loanError, setLoanError] = useState("");
  const [savingLoan, setSavingLoan] = useState(false);

  // Repayment modal
  const [repayLoan, setRepayLoan] = useState(null);
  const [repayForm, setRepayForm] = useState({
    payment_date: new Date().toISOString().slice(0, 10),
    principal_paid_inr: "",
    interest_paid_inr: "0",
    payment_mode: "bank_transfer",
    notes: "",
  });

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, cropsRes, analyticsRes, loansRes] = await Promise.all([
        listFarms(),
        listCrops(),
        fetchFinanceAnalytics({
          farm_id: farmFilter || undefined,
          crop_id: cropFilter || undefined,
          season: seasonFilter || undefined,
          month: monthFilter ? Number(monthFilter) : undefined,
          year: yearFilter ? Number(yearFilter) : undefined,
          from_date: fromDate || undefined,
          to_date: toDate || undefined,
        }),
        listLoans({ farm_id: farmFilter || undefined }),
      ]);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);
      setAnalytics(analyticsRes);
      setLoansData(loansRes);
    } catch (err) {
      setError(err?.message || "Unable to load financial overview.");
    } finally {
      setLoading(false);
    }
  }, [farmFilter, cropFilter, seasonFilter, monthFilter, yearFilter, fromDate, toDate]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const clearFilters = () => {
    setFarmFilter("");
    setCropFilter("");
    setSeasonFilter("");
    setMonthFilter("");
    setYearFilter("");
    setFromDate("");
    setToDate("");
  };

  const handleSaveLoan = async (e) => {
    e.preventDefault();
    setLoanError("");
    setLoanSuccess("");
    const principal = Number(loanForm.principal_amount_inr);
    const repaid = Number(loanForm.amount_repaid_inr || 0);
    if (loanForm.lender_name.trim().length < 2) {
      setLoanError("Enter a valid lender name.");
      return;
    }
    if (!principal || principal <= 0) {
      setLoanError("Principal amount must be greater than ₹0.");
      return;
    }
    if (repaid < 0 || repaid > principal) {
      setLoanError("Initial repaid amount cannot exceed principal.");
      return;
    }

    setSavingLoan(true);
    try {
      await createLoan({
        farm_id: loanForm.farm_id || null,
        lender_name: loanForm.lender_name.trim(),
        loan_purpose: loanForm.loan_purpose.trim() || null,
        principal_amount_inr: principal,
        interest_rate_pct: Number(loanForm.interest_rate_pct || 0),
        loan_date: loanForm.loan_date,
        repayment_schedule: loanForm.repayment_schedule || null,
        amount_repaid_inr: repaid,
        notes: loanForm.notes.trim() || null,
      });
      setShowLoanForm(false);
      setLoanForm(EMPTY_LOAN_FORM);
      setLoanSuccess("Loan recorded separately from operating farm income.");
      await loadAnalytics();
    } catch (err) {
      setLoanError(err?.message || "Unable to save loan.");
    } finally {
      setSavingLoan(false);
    }
  };

  const handleRepaySubmit = async (e) => {
    e.preventDefault();
    if (!repayLoan) return;
    setLoanError("");
    const pPaid = Number(repayForm.principal_paid_inr || 0);
    const iPaid = Number(repayForm.interest_paid_inr || 0);
    if (pPaid + iPaid <= 0) {
      setLoanError("Enter a positive principal or interest repayment amount.");
      return;
    }

    setSavingLoan(true);
    try {
      await recordLoanRepayment(repayLoan.id, {
        payment_date: repayForm.payment_date,
        principal_paid_inr: pPaid,
        interest_paid_inr: iPaid,
        payment_mode: repayForm.payment_mode || null,
        notes: repayForm.notes.trim() || null,
      });
      setRepayLoan(null);
      setLoanSuccess("Repayment recorded and outstanding loan principal updated.");
      await loadAnalytics();
    } catch (err) {
      setLoanError(err?.message || "Unable to record repayment.");
    } finally {
      setSavingLoan(false);
    }
  };

  const handleDeleteLoan = async (id) => {
    if (!window.confirm("Delete this loan record and its repayment history?")) return;
    try {
      await deleteLoan(id);
      setLoanSuccess("Loan deleted.");
      await loadAnalytics();
    } catch (err) {
      setError(err?.message || "Unable to delete loan.");
    }
  };

  const netTone =
    analytics?.profit_status === "profit"
      ? "success"
      : analytics?.profit_status === "loss"
        ? "error"
        : "neutral";

  const hasTransactions =
    analytics &&
    (Number(analytics.total_income_inr) > 0 || Number(analytics.total_expenses_inr) > 0);

  return (
    <div className="space-y-6">
      {/* Top Filters & Navigation */}
      <section className="space-y-3 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Filter by farm"
              value={farmFilter}
              onChange={(e) => setFarmFilter(e.target.value)}
              className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-950"
            >
              <option value="">All Farms</option>
              {farms.map((f) => (
                <option key={f.id} value={f.id}>{f.name}</option>
              ))}
            </select>

            <select
              aria-label="Filter by crop"
              value={cropFilter}
              onChange={(e) => setCropFilter(e.target.value)}
              className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-950"
            >
              <option value="">All Crops</option>
              {crops.map((c) => (
                <option key={c.id} value={c.id}>{c.crop_name}</option>
              ))}
            </select>

            <select
              aria-label="Filter by season"
              value={seasonFilter}
              onChange={(e) => setSeasonFilter(e.target.value)}
              className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-950"
            >
              <option value="">All Seasons</option>
              {SEASONS.map((s) => (
                <option key={s} value={s}>{s}</option>
              ))}
            </select>

            <select
              aria-label="Filter by month"
              value={monthFilter}
              onChange={(e) => setMonthFilter(e.target.value)}
              className="rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-1.5 text-xs"
            >
              <option value="">All Months</option>
              {Array.from({ length: 12 }, (_, idx) => idx + 1).map((m) => (
                <option key={m} value={m}>Month {String(m).padStart(2, "0")}</option>
              ))}
            </select>

            <input
              type="number"
              placeholder="Year"
              value={yearFilter}
              onChange={(e) => setYearFilter(e.target.value)}
              className="w-20 rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-1.5 text-xs"
            />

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
            <button
              type="button"
              onClick={clearFilters}
              className="rounded-xl border border-border-subtle px-2.5 py-1.5 text-xs text-slate-600 hover:bg-surface-muted"
            >
              Reset
            </button>
          </div>

          <div className="flex flex-wrap gap-2">
            <Link
              to="/finance/expenses"
              className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs font-semibold text-forest-900 hover:bg-surface-muted"
            >
              <Receipt className="h-3.5 w-3.5" />
              <span>Expenses</span>
            </Link>
            <Link
              to="/finance/income"
              className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs font-semibold text-forest-900 hover:bg-surface-muted"
            >
              <TrendingUp className="h-3.5 w-3.5" />
              <span>Income</span>
            </Link>
            <Link
              to="/reports"
              className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-forest-800"
            >
              <FileSpreadsheet className="h-3.5 w-3.5" />
              <span>Farm Reports</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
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
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Total Income</span>
                <TrendingUp className="h-4 w-4 text-agri-600" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-agri-700">
                {formatInr(Number(analytics.total_income_inr))}
              </p>
              <p className="mt-1 text-xs text-slate-500">Excludes loan disbursements</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Cash Received</span>
                <Banknote className="h-4 w-4 text-forest-800" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {formatInr(Number(analytics.received_income_inr))}
              </p>
              <p className="mt-1 text-xs text-slate-500">Settled income payments</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Pending Receivables</span>
                <Clock className="h-4 w-4 text-amber-600" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-amber-700">
                {formatInr(Number(analytics.pending_receivables_inr))}
              </p>
              <p className="mt-1 text-xs text-slate-500">Recorded but unpaid</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Total Expenses</span>
                <TrendingDown className="h-4 w-4 text-rose-600" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-rose-700">
                {formatInr(Number(analytics.total_expenses_inr))}
              </p>
              <p className="mt-1 text-xs text-slate-500">Actual input &amp; farm costs</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Net Profit / Loss</span>
                <Wallet className="h-4 w-4 text-forest-800" />
              </div>
              <div className="mt-2 flex items-center gap-2">
                <p className="font-display text-xl font-extrabold text-forest-950">
                  {formatInr(Number(analytics.net_profit_loss_inr))}
                </p>
                <StatusBadge label={analytics.profit_status} tone={netTone} />
              </div>
              <p className="mt-1 text-xs text-slate-500">Income minus expenses</p>
            </div>
          </div>

          {!hasTransactions ? (
            <section className="rounded-2xl border border-dashed border-border-subtle bg-white p-10 text-center">
              <Wallet className="mx-auto h-8 w-8 text-slate-400" />
              <h3 className="mt-3 font-display text-base font-bold text-forest-950">
                No Financial Transactions Recorded Yet
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Add your actual farm expenses and crop sale income to view charts, crop profitability, and cashflow metrics.
              </p>
            </section>
          ) : (
            <>
              {/* Charts Grid 1: Income vs Expenses + Monthly Net P&L */}
              <div className="grid gap-6 lg:grid-cols-12">
                <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
                  <h2 className="font-display text-base font-bold text-forest-950">
                    Income vs Expenses by Month (INR)
                  </h2>
                  <div className="mt-4 h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={analytics.monthly_trends.map((m) => ({
                          month: m.month,
                          income: Number(m.income_inr),
                          expenses: Number(m.expenses_inr),
                        }))}
                        margin={{ top: 8, right: 8, left: -8, bottom: 0 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                        <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip formatter={(v) => formatInr(v)} />
                        <Legend />
                        <Bar dataKey="income" name="Income" fill="#16a34a" radius={[5, 5, 0, 0]} />
                        <Bar dataKey="expenses" name="Expenses" fill="#dc2626" radius={[5, 5, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>

                <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
                  <h2 className="font-display text-base font-bold text-forest-950">
                    Monthly Net Profit / Loss (INR)
                  </h2>
                  <div className="mt-4 h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart
                        data={analytics.monthly_trends.map((m) => ({
                          month: m.month,
                          net: Number(m.net_inr),
                        }))}
                        margin={{ top: 8, right: 8, left: -8, bottom: 0 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                        <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip formatter={(v) => formatInr(v)} />
                        <Bar dataKey="net" name="Net P&L" radius={[5, 5, 0, 0]}>
                          {analytics.monthly_trends.map((m) => (
                            <Cell key={m.month} fill={Number(m.net_inr) >= 0 ? "#174431" : "#dc2626"} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>
              </div>

              {/* Charts Grid 2: Crop-wise Financial Performance + Expense Distribution */}
              <div className="grid gap-6 lg:grid-cols-12">
                <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-7">
                  <h2 className="font-display text-base font-bold text-forest-950">
                    Crop-Wise Financial Performance
                  </h2>
                  {analytics.crop_wise_profitability.length === 0 ? (
                    <p className="py-10 text-center text-xs text-slate-500">No crop-level records yet.</p>
                  ) : (
                    <>
                      <div className="mt-3 h-56 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart
                            data={analytics.crop_wise_profitability.map((c) => ({
                              crop: c.crop_name,
                              income: Number(c.total_income_inr),
                              expenses: Number(c.total_expenses_inr),
                            }))}
                            margin={{ top: 6, right: 6, left: -8, bottom: 0 }}
                          >
                            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                            <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                            <YAxis tick={{ fontSize: 11 }} />
                            <Tooltip formatter={(v) => formatInr(v)} />
                            <Legend />
                            <Bar dataKey="income" name="Income" fill="#16a34a" radius={[4, 4, 0, 0]} />
                            <Bar dataKey="expenses" name="Expenses" fill="#dc2626" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="mt-4 overflow-x-auto">
                        <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
                          <thead>
                            <tr className="text-[11px] font-bold uppercase text-slate-500">
                              <th className="py-1.5 pr-3">Crop</th>
                              <th className="py-1.5 pr-3">Income</th>
                              <th className="py-1.5 pr-3">Expenses</th>
                              <th className="py-1.5 pr-3">Net P&amp;L</th>
                              <th className="py-1.5">Status</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-border-subtle">
                            {analytics.crop_wise_profitability.map((c) => (
                              <tr key={c.crop_key}>
                                <td className="py-2 pr-3 font-semibold text-forest-950">{c.crop_name}</td>
                                <td className="py-2 pr-3 text-agri-700">{formatInr(Number(c.total_income_inr))}</td>
                                <td className="py-2 pr-3 text-rose-700">{formatInr(Number(c.total_expenses_inr))}</td>
                                <td className="py-2 pr-3 font-display font-bold">{formatInr(Number(c.net_profit_loss_inr))}</td>
                                <td className="py-2">
                                  <StatusBadge
                                    label={c.profit_status}
                                    tone={c.profit_status === "profit" ? "success" : c.profit_status === "loss" ? "error" : "neutral"}
                                  />
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    </>
                  )}
                </section>

                <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-5">
                  <h2 className="font-display text-base font-bold text-forest-950">
                    Expense Distribution
                  </h2>
                  {analytics.expenses_by_category.length === 0 ? (
                    <p className="py-12 text-center text-xs text-slate-500">No expenses recorded yet.</p>
                  ) : (
                    <div className="mt-3 flex flex-col items-center">
                      <div className="h-56 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <PieChart>
                            <Pie
                              data={analytics.expenses_by_category.map((c) => ({
                                name: c.label,
                                value: Number(c.amount_inr),
                              }))}
                              dataKey="value"
                              nameKey="name"
                              outerRadius={82}
                              label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                            >
                              {analytics.expenses_by_category.map((c, idx) => (
                                <Cell key={c.key} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                              ))}
                            </Pie>
                            <Tooltip formatter={(v) => formatInr(v)} />
                          </PieChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="mt-2 w-full space-y-1.5">
                        {analytics.expenses_by_category.map((c) => (
                          <div key={c.key} className="flex items-center justify-between rounded-lg bg-surface-canvas px-3 py-1.5 text-xs">
                            <span className="font-medium text-forest-950">{c.label}</span>
                            <span className="font-semibold">{formatInr(Number(c.amount_inr))} ({c.share_pct}%)</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </section>
              </div>

              {/* Recent Financial Transactions */}
              <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
                <h2 className="mb-3 font-display text-base font-bold text-forest-950">
                  Recent Financial Transactions ({analytics.recent_transactions.length})
                </h2>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
                    <thead>
                      <tr className="text-[11px] font-bold uppercase text-slate-500">
                        <th className="py-2 pr-3">Date</th>
                        <th className="py-2 pr-3">Type</th>
                        <th className="py-2 pr-3">Particulars</th>
                        <th className="py-2 pr-3">Crop / Farm</th>
                        <th className="py-2 pr-3">Amount</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border-subtle">
                      {analytics.recent_transactions.map((tx) => (
                        <tr key={`${tx.transaction_type}-${tx.id}`}>
                          <td className="py-2 pr-3 text-slate-600">{tx.transaction_date}</td>
                          <td className="py-2 pr-3">
                            <StatusBadge
                              label={tx.transaction_type}
                              tone={tx.transaction_type === "income" ? "success" : "warning"}
                            />
                          </td>
                          <td className="py-2 pr-3 font-medium text-forest-950">
                            {tx.title}
                            <span className="ml-1.5 text-[11px] text-slate-500">({tx.category_or_source})</span>
                          </td>
                          <td className="py-2 pr-3 text-slate-600">
                            {tx.crop_name || tx.farm_name || "General"}
                          </td>
                          <td className={`py-2 pr-3 font-display font-bold ${tx.transaction_type === "income" ? "text-agri-700" : "text-rose-700"}`}>
                            {tx.transaction_type === "income" ? "+" : "-"}{formatInr(Number(tx.amount_inr))}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
        </>
      ) : null}

      {/* Separate Agricultural Loans Section */}
      <section className="rounded-2xl border border-border-subtle bg-white p-5 sm:p-6 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle pb-4">
          <div className="flex items-center gap-2">
            <Landmark className="h-5 w-5 text-forest-900" />
            <div>
              <h2 className="font-display text-base font-bold text-forest-950">
                Agricultural Loans &amp; Credit Tracking (Separate from Income)
              </h2>
              <p className="text-xs text-slate-500">
                Loan principals, interest, repayments, and balances are tracked strictly outside farm operating profit.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => {
              setLoanError("");
              setShowLoanForm((p) => !p);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-forest-800"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Add Loan</span>
          </button>
        </div>

        {loanSuccess && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-agri-200 bg-agri-50 px-3.5 py-2.5 text-xs text-forest-900">
            <CheckCircle2 className="h-4 w-4 text-agri-700" />
            <span>{loanSuccess}</span>
          </div>
        )}

        {loanError && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
            {loanError}
          </div>
        )}

        {loansData.summary && (
          <div className="mt-4 grid gap-3 sm:grid-cols-4">
            <div className="rounded-xl bg-surface-canvas p-3.5 text-xs">
              <p className="text-slate-500">Total Principal Borrowed</p>
              <p className="mt-1 font-display text-lg font-bold text-forest-950">
                {formatInr(Number(loansData.summary.total_principal_inr))}
              </p>
            </div>
            <div className="rounded-xl bg-surface-canvas p-3.5 text-xs">
              <p className="text-slate-500">Principal Repaid</p>
              <p className="mt-1 font-display text-lg font-bold text-agri-700">
                {formatInr(Number(loansData.summary.total_principal_repaid_inr))}
              </p>
            </div>
            <div className="rounded-xl bg-surface-canvas p-3.5 text-xs">
              <p className="text-slate-500">Interest Paid</p>
              <p className="mt-1 font-display text-lg font-bold text-slate-800">
                {formatInr(Number(loansData.summary.total_interest_paid_inr))}
              </p>
            </div>
            <div className="rounded-xl bg-surface-canvas p-3.5 text-xs">
              <p className="text-slate-500">Outstanding Loan Principal</p>
              <p className="mt-1 font-display text-lg font-bold text-rose-700">
                {formatInr(Number(loansData.summary.total_outstanding_principal_inr))}
              </p>
            </div>
          </div>
        )}

        {showLoanForm && (
          <form onSubmit={handleSaveLoan} className="mt-4 grid gap-3 rounded-xl border border-agri-200 bg-surface-canvas p-4 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Lender Name *</label>
              <input
                type="text"
                value={loanForm.lender_name}
                onChange={(e) => setLoanForm((p) => ({ ...p, lender_name: e.target.value }))}
                placeholder="e.g., Cooperative Bank / KCC"
                className="mt-1 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Loan Amount (INR) *</label>
              <input
                type="number"
                step="0.01"
                min="1"
                value={loanForm.principal_amount_inr}
                onChange={(e) => setLoanForm((p) => ({ ...p, principal_amount_inr: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Interest Rate (% p.a.)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                max="100"
                value={loanForm.interest_rate_pct}
                onChange={(e) => setLoanForm((p) => ({ ...p, interest_rate_pct: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Loan Date *</label>
              <input
                type="date"
                value={loanForm.loan_date}
                onChange={(e) => setLoanForm((p) => ({ ...p, loan_date: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Repayment Schedule</label>
              <select
                value={loanForm.repayment_schedule}
                onChange={(e) => setLoanForm((p) => ({ ...p, repayment_schedule: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs"
              >
                <option value="seasonal">Seasonal</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Quarterly</option>
                <option value="lump_sum">Lump Sum</option>
                <option value="other">Other</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Amount Already Repaid (INR)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={loanForm.amount_repaid_inr}
                onChange={(e) => setLoanForm((p) => ({ ...p, amount_repaid_inr: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs"
              />
            </div>
            <div className="sm:col-span-3">
              <label className="block text-xs font-semibold text-slate-700">Purpose &amp; Notes</label>
              <input
                type="text"
                value={loanForm.notes}
                onChange={(e) => setLoanForm((p) => ({ ...p, notes: e.target.value }))}
                placeholder="e.g., Crop loan for Kharif paddy inputs"
                className="mt-1 w-full rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs"
              />
            </div>
            <div className="sm:col-span-3 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowLoanForm(false)}
                className="rounded-xl border border-border-subtle bg-white px-3.5 py-2 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingLoan}
                className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white"
              >
                {savingLoan && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                <span>Save Loan</span>
              </button>
            </div>
          </form>
        )}

        {loansData.items.length === 0 ? (
          <p className="mt-4 py-6 text-center text-xs text-slate-500">
            No agricultural loans recorded. Click &ldquo;Add Loan&rdquo; if you want to track credit separately.
          </p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-2 pr-3">Lender</th>
                  <th className="py-2 pr-3">Date &amp; Rate</th>
                  <th className="py-2 pr-3">Principal</th>
                  <th className="py-2 pr-3">Repaid / Interest</th>
                  <th className="py-2 pr-3">Outstanding</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {loansData.items.map((loan) => (
                  <tr key={loan.id}>
                    <td className="py-2.5 pr-3">
                      <p className="font-semibold text-forest-950">{loan.lender_name}</p>
                      {loan.notes && <p className="text-[11px] text-slate-500">{loan.notes}</p>}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {loan.loan_date} &bull; {loan.interest_rate_pct}% ({loan.repayment_schedule || "N/A"})
                    </td>
                    <td className="py-2.5 pr-3 font-semibold">{formatInr(Number(loan.principal_amount_inr))}</td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {formatInr(Number(loan.amount_repaid_inr))} / {formatInr(Number(loan.interest_paid_inr))} int.
                    </td>
                    <td className="py-2.5 pr-3 font-display font-bold text-rose-700">
                      {formatInr(Number(loan.outstanding_principal_inr))}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge label={loan.status} tone={loan.status === "closed" ? "success" : "warning"} />
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        {loan.status === "active" && (
                          <button
                            type="button"
                            onClick={() => {
                              setLoanError("");
                              setRepayLoan(loan);
                            }}
                            className="rounded-lg border border-agri-200 bg-agri-50 px-2.5 py-1 text-[11px] font-semibold text-forest-950 hover:bg-agri-100"
                          >
                            Repay
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleDeleteLoan(loan.id)}
                          className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Loan Repayment Modal */}
      {repayLoan && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="mb-3 flex items-center justify-between border-b border-border-subtle pb-3">
              <h3 className="font-display text-base font-bold text-forest-950">
                Record Repayment &bull; {repayLoan.lender_name}
              </h3>
              <button type="button" onClick={() => setRepayLoan(null)} className="rounded-lg p-1 text-slate-500">
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="mb-3 text-xs text-slate-600">
              Outstanding Principal: <strong>{formatInr(Number(repayLoan.outstanding_principal_inr))}</strong>
            </p>
            <form onSubmit={handleRepaySubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700">Payment Date *</label>
                <input
                  type="date"
                  value={repayForm.payment_date}
                  onChange={(e) => setRepayForm((p) => ({ ...p, payment_date: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700">Principal Paid (INR)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={repayForm.principal_paid_inr}
                  onChange={(e) => setRepayForm((p) => ({ ...p, principal_paid_inr: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700">Interest Paid (INR)</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={repayForm.interest_paid_inr}
                  onChange={(e) => setRepayForm((p) => ({ ...p, interest_paid_inr: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-700">Notes</label>
                <input
                  type="text"
                  value={repayForm.notes}
                  onChange={(e) => setRepayForm((p) => ({ ...p, notes: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setRepayLoan(null)} className="rounded-xl border px-3.5 py-2 font-semibold">
                  Cancel
                </button>
                <button type="submit" disabled={savingLoan} className="rounded-xl bg-forest-900 px-4 py-2 font-semibold text-white">
                  Save Repayment
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
