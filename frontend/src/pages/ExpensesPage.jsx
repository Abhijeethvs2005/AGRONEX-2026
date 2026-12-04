import {
  AlertCircle,
  Edit3,
  Loader2,
  Plus,
  Receipt,
  Trash2,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "../components/StatusBadge";
import { listCrops } from "../services/cropService";
import { listFarms } from "../services/farmService";
import {
  createExpense,
  deleteExpense,
  listExpenses,
  updateExpense,
} from "../services/financeService";
import { formatInr } from "../utils/formatters";

const EXPENSE_CATEGORIES = [
  { value: "seeds", label: "Seeds" },
  { value: "fertilizer", label: "Fertilizers" },
  { value: "labor", label: "Labour" },
  { value: "irrigation", label: "Irrigation" },
  { value: "machinery", label: "Machinery" },
  { value: "transport", label: "Transportation" },
  { value: "pesticide", label: "Crop Protection" },
  { value: "other", label: "Other Expenses" },
];

const PAYMENT_MODES = [
  { value: "", label: "Unspecified" },
  { value: "cash", label: "Cash" },
  { value: "upi", label: "UPI" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "credit", label: "Credit" },
];

const EMPTY_FORM = {
  farm_id: "",
  crop_id: "",
  category: "seeds",
  description: "",
  amount_inr: "",
  expense_date: new Date().toISOString().slice(0, 10),
  payment_mode: "",
};

export function ExpensesPage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [expenses, setExpenses] = useState([]);
  const [totalAmount, setTotalAmount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Filters
  const [filterCategory, setFilterCategory] = useState("");
  const [filterFarmId, setFilterFarmId] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  // Form
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, cropsRes, expRes] = await Promise.all([
        listFarms(),
        listCrops(),
        listExpenses({
          category: filterCategory || undefined,
          farm_id: filterFarmId || undefined,
          from_date: fromDate || undefined,
          to_date: toDate || undefined,
        }),
      ]);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);
      setExpenses(expRes.items || []);
      setTotalAmount(Number(expRes.total_amount_inr || 0));
    } catch (err) {
      setError(err?.message || "Failed to load expenses.");
    } finally {
      setLoading(false);
    }
  }, [filterCategory, filterFarmId, fromDate, toDate]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setShowForm(true);
  };

  const openEdit = (exp) => {
    setEditingId(exp.id);
    setForm({
      farm_id: exp.farm_id || "",
      crop_id: exp.crop_id || "",
      category: exp.category,
      description: exp.description,
      amount_inr: String(exp.amount_inr),
      expense_date: exp.expense_date,
      payment_mode: exp.payment_mode || "",
    });
    setFormError("");
    setShowForm(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");

    if (form.description.trim().length < 2) {
      setFormError("Description must contain at least 2 characters.");
      return;
    }
    const amt = Number(form.amount_inr);
    if (!form.amount_inr || Number.isNaN(amt) || amt <= 0) {
      setFormError("Amount must be greater than ₹0.");
      return;
    }

    const payload = {
      farm_id: form.farm_id || null,
      crop_id: form.crop_id || null,
      category: form.category,
      description: form.description.trim(),
      amount_inr: amt,
      expense_date: form.expense_date,
      payment_mode: form.payment_mode || null,
    };

    setSaving(true);
    try {
      if (editingId) {
        await updateExpense(editingId, payload);
      } else {
        await createExpense(payload);
      }
      setShowForm(false);
      await loadData();
    } catch (err) {
      setFormError(err?.message || "Unable to save expense.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this expense record?")) return;
    try {
      await deleteExpense(id);
      await loadData();
    } catch (err) {
      setError(err?.message || "Unable to delete expense.");
    }
  };

  const categoryLabel = (val) =>
    EXPENSE_CATEGORIES.find((c) => c.value === val)?.label || val;

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Filtered Expense Total
          </p>
          <p className="font-display text-2xl font-extrabold text-forest-950">
            {formatInr(totalAmount)}
          </p>
        </div>

        <button
          type="button"
          onClick={openCreate}
          className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-forest-800"
        >
          <Plus className="h-4 w-4" />
          <span>Add Expense</span>
        </button>
      </section>

      {/* Filters */}
      <section className="grid gap-3 rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)] sm:grid-cols-4">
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
          aria-label="Filter by farm"
          value={filterFarmId}
          onChange={(e) => setFilterFarmId(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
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
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
        />

        <input
          type="date"
          aria-label="To date"
          value={toDate}
          onChange={(e) => setToDate(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
        />
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {showForm && (
        <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
          <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
            <h2 className="font-display text-base font-bold text-forest-950">
              {editingId ? "Edit Expense" : "Record New Expense"}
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
              <label className="block text-xs font-semibold text-slate-700">Expense Date *</label>
              <input
                type="date"
                value={form.expense_date}
                onChange={(e) => setForm((p) => ({ ...p, expense_date: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div className="sm:col-span-2 lg:col-span-3">
              <label className="block text-xs font-semibold text-slate-700">Description *</label>
              <input
                type="text"
                value={form.description}
                onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
                placeholder="e.g., Manual weeding labour (3 workers)"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Associate Farm (Optional)</label>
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
              <label className="block text-xs font-semibold text-slate-700">Associate Crop (Optional)</label>
              <select
                value={form.crop_id}
                onChange={(e) => setForm((p) => ({ ...p, crop_id: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                <option value="">General / Unassigned</option>
                {crops.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.crop_name} ({c.farm_name || "Farm"})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Payment Mode</label>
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

      {/* Expenses Ledger */}
      <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="mb-3 flex items-center gap-2">
          <Receipt className="h-4 w-4 text-agri-700" />
          <h3 className="font-display text-base font-bold text-forest-950">
            Expense History ({expenses.length})
          </h3>
        </div>

        {loading ? (
          <div className="h-40 animate-pulse rounded-xl bg-surface-muted" />
        ) : expenses.length === 0 ? (
          <p className="py-8 text-center text-xs text-slate-500">
            No expense records match the selected filters.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-2 pr-3">Date</th>
                  <th className="py-2 pr-3">Category</th>
                  <th className="py-2 pr-3">Description</th>
                  <th className="py-2 pr-3">Farm / Crop</th>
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
                    <td className="py-2.5 pr-3 font-medium text-forest-950">
                      {exp.description}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {exp.farm_name || "General"}
                      {exp.crop_name ? ` • ${exp.crop_name}` : ""}
                    </td>
                    <td className="py-2.5 pr-3 font-display font-bold text-slate-900">
                      {formatInr(Number(exp.amount_inr))}
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => openEdit(exp)}
                          className="rounded-lg p-1.5 text-slate-600 hover:bg-surface-muted"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(exp.id)}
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
    </div>
  );
}
