import {
  AlertCircle,
  CheckCircle2,
  Edit3,
  Eye,
  FileText,
  Loader2,
  Plus,
  Receipt,
  Search,
  Trash2,
  Upload,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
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
import { listCrops } from "../services/cropService";
import { listFarms } from "../services/farmService";
import {
  createExpense,
  deleteExpense,
  fetchExpenseReceiptBlob,
  listExpenses,
  updateExpense,
  uploadExpenseReceipt,
} from "../services/financeService";
import { formatInr } from "../utils/formatters";

const EXPENSE_CATEGORIES = [
  { value: "seeds", label: "Seeds" },
  { value: "fertilizers", label: "Fertilizers" },
  { value: "pesticides", label: "Pesticides" },
  { value: "labour", label: "Labour" },
  { value: "irrigation", label: "Irrigation" },
  { value: "machinery", label: "Machinery" },
  { value: "fuel", label: "Fuel" },
  { value: "transportation", label: "Transportation" },
  { value: "land_preparation", label: "Land Preparation" },
  { value: "equipment_maintenance", label: "Equipment Maintenance" },
  { value: "electricity", label: "Electricity" },
  { value: "storage", label: "Storage" },
  { value: "other", label: "Other Expenses" },
];

const SEASONS = ["Kharif", "Rabi", "Summer", "Perennial", "Whole Year"];

const PAYMENT_MODES = [
  { value: "", label: "Unspecified" },
  { value: "cash", label: "Cash" },
  { value: "upi", label: "UPI" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "credit", label: "Credit" },
];

const EMPTY_FORM = {
  title: "",
  farm_id: "",
  crop_id: "",
  category: "seeds",
  season: "",
  description: "",
  amount_inr: "",
  expense_date: new Date().toISOString().slice(0, 10),
  payment_mode: "",
};

const CATEGORY_ALIASES = {
  fertilizer: "Fertilizers",
  fertilizers: "Fertilizers",
  pesticide: "Pesticides",
  pesticides: "Pesticides",
  labor: "Labour",
  labour: "Labour",
  transport: "Transportation",
  transportation: "Transportation",
};

export function ExpensesPage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [expenseData, setExpenseData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  // Filters
  const [searchText, setSearchText] = useState("");
  const [filterCategory, setFilterCategory] = useState("");
  const [filterFarmId, setFilterFarmId] = useState("");
  const [filterCropId, setFilterCropId] = useState("");
  const [filterSeason, setFilterSeason] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  // Form
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [receiptFile, setReceiptFile] = useState(null);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  // Detail modal
  const [detailExp, setDetailExp] = useState(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, cropsRes, expRes] = await Promise.all([
        listFarms(),
        listCrops(),
        listExpenses({
          search: searchText.trim() || undefined,
          category: filterCategory || undefined,
          farm_id: filterFarmId || undefined,
          crop_id: filterCropId || undefined,
          season: filterSeason || undefined,
          from_date: fromDate || undefined,
          to_date: toDate || undefined,
        }),
      ]);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);
      setExpenseData(expRes);
    } catch (err) {
      setError(err?.message || "Failed to load expenses.");
    } finally {
      setLoading(false);
    }
  }, [searchText, filterCategory, filterFarmId, filterCropId, filterSeason, fromDate, toDate]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setReceiptFile(null);
    setFormError("");
    setSuccessMsg("");
    setShowForm(true);
  };

  const openEdit = (exp) => {
    setEditingId(exp.id);
    const normalizedCat =
      exp.category === "fertilizer"
        ? "fertilizers"
        : exp.category === "pesticide"
          ? "pesticides"
          : exp.category === "labor"
            ? "labour"
            : exp.category === "transport"
              ? "transportation"
              : exp.category;
    setForm({
      title: exp.title || "",
      farm_id: exp.farm_id || "",
      crop_id: exp.crop_id || "",
      category: normalizedCat,
      season: exp.season || "",
      description: exp.description,
      amount_inr: String(exp.amount_inr),
      expense_date: exp.expense_date,
      payment_mode: exp.payment_mode || "",
    });
    setReceiptFile(null);
    setFormError("");
    setSuccessMsg("");
    setShowForm(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");
    setSuccessMsg("");

    if (form.description.trim().length < 2) {
      setFormError("Description must contain at least 2 characters.");
      return;
    }
    const amt = Number(form.amount_inr);
    if (!form.amount_inr || Number.isNaN(amt) || amt <= 0) {
      setFormError("Amount must be greater than ₹0.");
      return;
    }
    if (receiptFile && receiptFile.size > 2 * 1024 * 1024) {
      setFormError("Receipt attachment cannot exceed 2 MB.");
      return;
    }

    const payload = {
      title: form.title.trim() || null,
      farm_id: form.farm_id || null,
      crop_id: form.crop_id || null,
      category: form.category,
      season: form.season || null,
      description: form.description.trim(),
      amount_inr: amt,
      expense_date: form.expense_date,
      payment_mode: form.payment_mode || null,
    };

    setSaving(true);
    try {
      const saved = editingId
        ? await updateExpense(editingId, payload)
        : await createExpense(payload);
      if (receiptFile && saved?.id) {
        await uploadExpenseReceipt(saved.id, receiptFile);
      }
      setShowForm(false);
      setReceiptFile(null);
      setSuccessMsg(editingId ? "Expense updated and financial summaries recalculated." : "Expense recorded and synced with Farm Finance & Reports.");
      await loadData();
    } catch (err) {
      setFormError(err?.message || "Unable to save expense.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this expense record? All finance and report totals will recalculate.")) return;
    setSuccessMsg("");
    try {
      await deleteExpense(id);
      if (detailExp?.id === id) setDetailExp(null);
      setSuccessMsg("Expense deleted and financial totals updated.");
      await loadData();
    } catch (err) {
      setError(err?.message || "Unable to delete expense.");
    }
  };

  const handleViewReceipt = async (expId) => {
    try {
      const blob = await fetchExpenseReceiptBlob(expId);
      const url = URL.createObjectURL(blob);
      window.open(url, "_blank", "noopener,noreferrer");
      setTimeout(() => URL.revokeObjectURL(url), 60000);
    } catch (err) {
      setError(err?.message || "Unable to load receipt attachment.");
    }
  };

  const categoryLabel = (val) =>
    CATEGORY_ALIASES[val] || EXPENSE_CATEGORIES.find((c) => c.value === val)?.label || val;

  const expenses = expenseData?.items || [];

  return (
    <div className="space-y-6">
      {/* KPI Summary Cards */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Total Filtered Expenses
          </p>
          <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
            {formatInr(Number(expenseData?.total_amount_inr || 0))}
          </p>
          <p className="mt-1 text-xs text-slate-500">{expenses.length} recorded entries</p>
        </div>

        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Current Month
          </p>
          <p className="mt-2 font-display text-2xl font-extrabold text-rose-700">
            {formatInr(Number(expenseData?.current_month_inr || 0))}
          </p>
          <p className="mt-1 text-xs text-slate-500">This calendar month</p>
        </div>

        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Previous Month
          </p>
          <p className="mt-2 font-display text-2xl font-extrabold text-slate-800">
            {formatInr(Number(expenseData?.previous_month_inr || 0))}
          </p>
          <p className="mt-1 text-xs text-slate-500">Prior calendar month</p>
        </div>

        <div className="flex flex-col justify-between rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Expense Actions
            </p>
            <p className="mt-1 text-xs text-slate-500">Syncs with Farm Finance &amp; Reports</p>
          </div>
          <button
            type="button"
            onClick={openCreate}
            className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-forest-800"
          >
            <Plus className="h-4 w-4" />
            <span>Add Expense</span>
          </button>
        </div>
      </section>

      {successMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-agri-200 bg-agri-50 px-4 py-3 text-xs font-medium text-forest-900">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-agri-700" />
          <span>{successMsg}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Search & Filters */}
      <section className="grid gap-3 rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)] sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative lg:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Search title, description, crop..."
            className="w-full rounded-xl border border-border-subtle bg-surface-canvas py-2 pl-8 pr-3 text-xs"
          />
        </div>

        <select
          aria-label="Filter by category"
          value={filterCategory}
          onChange={(e) => setFilterCategory(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
        >
          <option value="">All Categories</option>
          {EXPENSE_CATEGORIES.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by crop"
          value={filterCropId}
          onChange={(e) => setFilterCropId(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
        >
          <option value="">All Crops</option>
          {crops.map((c) => (
            <option key={c.id} value={c.id}>
              {c.crop_name}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by season"
          value={filterSeason}
          onChange={(e) => setFilterSeason(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
        >
          <option value="">All Seasons</option>
          {SEASONS.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>

        <div className="flex gap-2">
          <input
            type="date"
            aria-label="From date"
            value={fromDate}
            onChange={(e) => setFromDate(e.target.value)}
            className="w-full rounded-xl border border-border-subtle bg-surface-canvas px-2 py-2 text-xs"
          />
          <input
            type="date"
            aria-label="To date"
            value={toDate}
            onChange={(e) => setToDate(e.target.value)}
            className="w-full rounded-xl border border-border-subtle bg-surface-canvas px-2 py-2 text-xs"
          />
        </div>
      </section>

      {showForm && (
        <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
          <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
            <h2 className="font-display text-base font-bold text-forest-950">
              {editingId ? "Edit Expense Record" : "Record New Expense"}
            </h2>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded-lg p-1 text-slate-500 hover:bg-surface-muted"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          {formError && (
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs text-rose-800">
              {formError}
            </div>
          )}

          <form onSubmit={handleSave} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Expense Title</label>
              <input
                type="text"
                value={form.title}
                onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))}
                placeholder="e.g., DAP Fertilizer Bag Purchase"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Category *</label>
              <select
                value={form.category}
                onChange={(e) => setForm((p) => ({ ...p, category: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                {EXPENSE_CATEGORIES.map((c) => (
                  <option key={c.value} value={c.value}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Amount (INR) *</label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={form.amount_inr}
                onChange={(e) => setForm((p) => ({ ...p, amount_inr: e.target.value }))}
                placeholder="e.g., 1350"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Date *</label>
              <input
                type="date"
                value={form.expense_date}
                onChange={(e) => setForm((p) => ({ ...p, expense_date: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Related Crop</label>
              <select
                value={form.crop_id}
                onChange={(e) => setForm((p) => ({ ...p, crop_id: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                <option value="">General / Unassigned</option>
                {crops.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.crop_name} ({c.season})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Farming Season</label>
              <select
                value={form.season}
                onChange={(e) => setForm((p) => ({ ...p, season: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                <option value="">Auto / Unspecified</option>
                {SEASONS.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Related Farm</label>
              <select
                value={form.farm_id}
                onChange={(e) => setForm((p) => ({ ...p, farm_id: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                <option value="">General / Unassigned</option>
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Payment Method</label>
              <select
                value={form.payment_mode}
                onChange={(e) => setForm((p) => ({ ...p, payment_mode: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                {PAYMENT_MODES.map((m) => (
                  <option key={m.value} value={m.value}>
                    {m.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Receipt Attachment (Optional, max 2 MB)</label>
              <label className="mt-1 flex cursor-pointer items-center gap-2 rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-700 hover:border-agri-500">
                <Upload className="h-3.5 w-3.5 text-agri-700" />
                <span className="truncate">{receiptFile ? receiptFile.name : "Upload JPEG / PNG / PDF"}</span>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp,application/pdf"
                  onChange={(e) => setReceiptFile(e.target.files?.[0] || null)}
                  className="sr-only"
                />
              </label>
            </div>

            <div className="sm:col-span-2 lg:col-span-3">
              <label className="block text-xs font-semibold text-slate-700">Description *</label>
              <input
                type="text"
                value={form.description}
                onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
                placeholder="e.g., Manual weeding labour (3 workers for 2 days)"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div className="sm:col-span-2 lg:col-span-3 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="rounded-xl border border-border-subtle px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-60"
              >
                {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                <span>{editingId ? "Update Expense" : "Save Expense"}</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Expense Analytics Charts */}
      {expenseData && (expenseData.by_category?.length > 0 || expenseData.monthly_trends?.length > 0) && (
        <div className="grid gap-6 lg:grid-cols-12">
          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
            <h3 className="font-display text-sm font-bold text-forest-950">Category-Wise Expenses</h3>
            <div className="mt-3 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={expenseData.by_category.map((c) => ({
                    name: c.label,
                    amount: Number(c.amount_inr),
                  }))}
                  margin={{ top: 6, right: 6, left: -10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                  <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => formatInr(v)} />
                  <Bar dataKey="amount" name="Expenses" fill="#174431" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>

          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
            <h3 className="font-display text-sm font-bold text-forest-950">Monthly Expense Trend</h3>
            <div className="mt-3 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={expenseData.monthly_trends.map((m) => ({
                    month: m.month,
                    expenses: Number(m.expenses_inr),
                  }))}
                  margin={{ top: 6, right: 6, left: -10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => formatInr(v)} />
                  <Bar dataKey="expenses" name="Monthly Spend" fill="#dc2626" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
        </div>
      )}

      {/* Expenses Ledger */}
      <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Receipt className="h-4 w-4 text-agri-700" />
            <h3 className="font-display text-base font-bold text-forest-950">
              Expense History ({expenses.length})
            </h3>
          </div>
          {expenseData?.by_crop?.length > 0 && (
            <div className="flex flex-wrap gap-2 text-[11px]">
              {expenseData.by_crop.slice(0, 4).map((c) => (
                <span key={c.key} className="rounded-lg bg-surface-canvas px-2.5 py-1 text-slate-700">
                  {c.label}: <strong>{formatInr(Number(c.amount_inr))}</strong>
                </span>
              ))}
            </div>
          )}
        </div>

        {loading ? (
          <div className="h-40 animate-pulse rounded-xl bg-surface-muted" />
        ) : expenses.length === 0 ? (
          <p className="py-10 text-center text-xs text-slate-500">
            No expense records match the selected filters. Click &ldquo;Add Expense&rdquo; to record your first farm cost.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-2 pr-3">Date</th>
                  <th className="py-2 pr-3">Category</th>
                  <th className="py-2 pr-3">Title &amp; Description</th>
                  <th className="py-2 pr-3">Crop / Season</th>
                  <th className="py-2 pr-3">Mode</th>
                  <th className="py-2 pr-3">Amount</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {expenses.map((exp) => (
                  <tr key={exp.id}>
                    <td className="py-2.5 pr-3 text-slate-600">{exp.expense_date}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge label={categoryLabel(exp.category)} tone="neutral" />
                    </td>
                    <td className="py-2.5 pr-3">
                      <p className="font-semibold text-forest-950">{exp.title || exp.description}</p>
                      {exp.title && exp.title !== exp.description && (
                        <p className="text-[11px] text-slate-500">{exp.description}</p>
                      )}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {exp.crop_name || exp.farm_name || "General"}
                      {exp.season ? ` • ${exp.season}` : ""}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {(exp.payment_mode || "-").replace("_", " ").toUpperCase()}
                    </td>
                    <td className="py-2.5 pr-3 font-display font-bold text-slate-900">
                      {formatInr(Number(exp.amount_inr))}
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-1">
                        {exp.has_receipt && (
                          <button
                            type="button"
                            onClick={() => handleViewReceipt(exp.id)}
                            title="Open receipt attachment"
                            className="rounded-lg p-1.5 text-agri-700 hover:bg-agri-50"
                          >
                            <FileText className="h-3.5 w-3.5" />
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => setDetailExp(exp)}
                          title="View details"
                          className="rounded-lg p-1.5 text-slate-600 hover:bg-surface-muted"
                        >
                          <Eye className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => openEdit(exp)}
                          title="Edit expense"
                          className="rounded-lg p-1.5 text-slate-600 hover:bg-surface-muted"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(exp.id)}
                          title="Delete expense"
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

      {/* Expense Details Modal */}
      {detailExp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="mb-3 flex items-center justify-between border-b border-border-subtle pb-3">
              <h3 className="font-display text-base font-bold text-forest-950">Expense Details</h3>
              <button
                type="button"
                onClick={() => setDetailExp(null)}
                className="rounded-lg p-1 text-slate-500 hover:bg-surface-muted"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <dl className="space-y-2 text-xs">
              <div className="flex justify-between">
                <dt className="text-slate-500">Title:</dt>
                <dd className="font-semibold text-forest-950">{detailExp.title || detailExp.description}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Category:</dt>
                <dd className="font-semibold">{categoryLabel(detailExp.category)}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Amount:</dt>
                <dd className="font-display text-sm font-bold text-rose-700">{formatInr(Number(detailExp.amount_inr))}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Date:</dt>
                <dd>{detailExp.expense_date}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Farm / Crop:</dt>
                <dd>{detailExp.farm_name || "General"}{detailExp.crop_name ? ` • ${detailExp.crop_name}` : ""}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Season:</dt>
                <dd>{detailExp.season || "Unspecified"}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500">Payment Method:</dt>
                <dd>{(detailExp.payment_mode || "Unspecified").replace("_", " ").toUpperCase()}</dd>
              </div>
              <div className="pt-2">
                <dt className="text-slate-500">Description:</dt>
                <dd className="mt-1 rounded-lg bg-surface-canvas p-2.5 text-slate-700">{detailExp.description}</dd>
              </div>
            </dl>
            <div className="mt-4 flex justify-end gap-2">
              {detailExp.has_receipt && (
                <button
                  type="button"
                  onClick={() => handleViewReceipt(detailExp.id)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-agri-200 bg-agri-50 px-3.5 py-2 text-xs font-semibold text-forest-950"
                >
                  <FileText className="h-3.5 w-3.5" />
                  <span>View Receipt</span>
                </button>
              )}
              <button
                type="button"
                onClick={() => setDetailExp(null)}
                className="rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
