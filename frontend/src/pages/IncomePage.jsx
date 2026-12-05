import {
  AlertCircle,
  BarChart3,
  Edit3,
  Info,
  Loader2,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "../components/StatusBadge";
import { listCrops } from "../services/cropService";
import { listFarms } from "../services/farmService";
import {
  createIncome,
  deleteIncome,
  listIncome,
  updateIncome,
} from "../services/financeService";
import { formatInr } from "../utils/formatters";

const SOURCE_TYPES = [
  { value: "crop_sale", label: "Crop Sale" },
  { value: "byproduct", label: "Harvest Byproduct" },
  { value: "subsidy", label: "Government Subsidy" },
  { value: "fpo_dividend", label: "FPO Dividend" },
  { value: "other", label: "Other Income" },
];

const EMPTY_FORM = {
  farm_id: "",
  crop_id: "",
  source_type: "crop_sale",
  description: "",
  quantity_quintals: "",
  price_per_quintal_inr: "",
  amount_inr: "",
  buyer_or_mandi: "",
  income_date: new Date().toISOString().slice(0, 10),
};

export function IncomePage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [records, setRecords] = useState([]);
  const [totalAmount, setTotalAmount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [filterFarmId, setFilterFarmId] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, cropsRes, incRes] = await Promise.all([
        listFarms(),
        listCrops(),
        listIncome({
          farm_id: filterFarmId || undefined,
          from_date: fromDate || undefined,
          to_date: toDate || undefined,
        }),
      ]);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);
      setRecords(incRes.items || []);
      setTotalAmount(Number(incRes.total_amount_inr || 0));
    } catch (err) {
      setError(err?.message || "Failed to load income records.");
    } finally {
      setLoading(false);
    }
  }, [filterFarmId, fromDate, toDate]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleQtyOrRateChange = (field, val) => {
    setForm((prev) => {
      const next = { ...prev, [field]: val };
      const q = Number(next.quantity_quintals);
      const r = Number(next.price_per_quintal_inr);
      if (next.quantity_quintals !== "" && next.price_per_quintal_inr !== "" && !Number.isNaN(q) && !Number.isNaN(r)) {
        next.amount_inr = (q * r).toFixed(2);
      }
      return next;
    });
  };

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setShowForm(true);
  };

  const openEdit = (inc) => {
    setEditingId(inc.id);
    setForm({
      farm_id: inc.farm_id || "",
      crop_id: inc.crop_id || "",
      source_type: inc.source_type,
      description: inc.description,
      quantity_quintals: inc.quantity_quintals !== null ? String(inc.quantity_quintals) : "",
      price_per_quintal_inr:
        inc.price_per_quintal_inr !== null ? String(inc.price_per_quintal_inr) : "",
      amount_inr: String(inc.amount_inr),
      buyer_or_mandi: inc.buyer_or_mandi || "",
      income_date: inc.income_date,
    });
    setFormError("");
    setShowForm(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");

    if (form.description.trim().length < 2) {
      setFormError("Description must be at least 2 characters.");
      return;
    }
    const amt = Number(form.amount_inr);
    if (!form.amount_inr || Number.isNaN(amt) || amt <= 0) {
      setFormError("Actual income amount must be greater than ₹0.");
      return;
    }

    const payload = {
      farm_id: form.farm_id || null,
      crop_id: form.crop_id || null,
      source_type: form.source_type,
      description: form.description.trim(),
      quantity_quintals:
        form.quantity_quintals !== "" ? Number(form.quantity_quintals) : null,
      price_per_quintal_inr:
        form.price_per_quintal_inr !== ""
          ? Number(form.price_per_quintal_inr)
          : null,
      amount_inr: amt,
      buyer_or_mandi: form.buyer_or_mandi.trim() || null,
      income_date: form.income_date,
    };

    setSaving(true);
    try {
      if (editingId) {
        await updateIncome(editingId, payload);
      } else {
        await createIncome(payload);
      }
      setShowForm(false);
      await loadData();
    } catch (err) {
      setFormError(err?.message || "Unable to save income record.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this income record?")) return;
    try {
      await deleteIncome(id);
      await loadData();
    } catch (err) {
      setError(err?.message || "Unable to delete income record.");
    }
  };

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Total Realized Income (Actual Only)
          </p>
          <p className="font-display text-2xl font-extrabold text-agri-700">
            {formatInr(totalAmount)}
          </p>
        </div>

        <button
          type="button"
          onClick={openCreate}
          className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-forest-800"
        >
          <Plus className="h-4 w-4" />
          <span>Record Harvest Income</span>
        </button>
      </section>

      <div className="flex items-start gap-2.5 rounded-2xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-xs text-sky-950">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
        <span>
          Record only completed sales and realized income here. Expected or
          estimated harvest values are never mixed into actual income totals.
        </span>
      </div>

      {/* Filters */}
      <section className="grid gap-3 rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)] sm:grid-cols-3">
        <select
          aria-label="Filter income by farm"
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
          value={fromDate}
          onChange={(e) => setFromDate(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
        />
        <input
          type="date"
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
              {editingId ? "Edit Income Record" : "Record Crop Sale / Harvest Income"}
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
              <label className="block text-xs font-semibold text-slate-700">Source Type *</label>
              <select
                value={form.source_type}
                onChange={(e) => setForm((p) => ({ ...p, source_type: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                {SOURCE_TYPES.map((s) => (
                  <option key={s.value} value={s.value}>
                    {s.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Income Date *</label>
              <input
                type="date"
                value={form.income_date}
                onChange={(e) => setForm((p) => ({ ...p, income_date: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Buyer / APMC Mandi</label>
              <input
                type="text"
                value={form.buyer_or_mandi}
                onChange={(e) => setForm((p) => ({ ...p, buyer_or_mandi: e.target.value }))}
                placeholder="e.g., Shivamogga APMC"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Quantity (Quintals, Optional)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.quantity_quintals}
                onChange={(e) => handleQtyOrRateChange("quantity_quintals", e.target.value)}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Rate / Quintal (INR, Optional)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.price_per_quintal_inr}
                onChange={(e) => handleQtyOrRateChange("price_per_quintal_inr", e.target.value)}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Actual Amount Received (INR) *</label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={form.amount_inr}
                onChange={(e) => setForm((p) => ({ ...p, amount_inr: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div className="sm:col-span-2 lg:col-span-3">
              <label className="block text-xs font-semibold text-slate-700">Description *</label>
              <input
                type="text"
                value={form.description}
                onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
                placeholder="e.g., Sale of Mangala arecanut lot 1"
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
                <span>{editingId ? "Update Income" : "Save Income"}</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Income History */}
      <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="mb-3 flex items-center gap-2">
          <BarChart3 className="h-4 w-4 text-agri-700" />
          <h3 className="font-display text-base font-bold text-forest-950">
            Income History ({records.length})
          </h3>
        </div>

        {loading ? (
          <div className="h-40 animate-pulse rounded-xl bg-surface-muted" />
        ) : records.length === 0 ? (
          <p className="py-8 text-center text-xs text-slate-500">
            No actual income records yet.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-2 pr-3">Date</th>
                  <th className="py-2 pr-3">Source</th>
                  <th className="py-2 pr-3">Description &amp; Buyer</th>
                  <th className="py-2 pr-3">Farm / Crop</th>
                  <th className="py-2 pr-3">Amount</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {records.map((inc) => (
                  <tr key={inc.id}>
                    <td className="py-2.5 pr-3 text-slate-600">{inc.income_date}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge label={inc.source_type.replace("_", " ")} tone="success" />
                    </td>
                    <td className="py-2.5 pr-3">
                      <p className="font-medium text-forest-950">{inc.description}</p>
                      <p className="text-[11px] text-slate-500">
                        {inc.buyer_or_mandi || "Direct buyer"}
                        {inc.quantity_quintals ? ` • ${inc.quantity_quintals} qtl` : ""}
                      </p>
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {inc.farm_name || "General"}
                      {inc.crop_name ? ` • ${inc.crop_name}` : ""}
                    </td>
                    <td className="py-2.5 pr-3 font-display font-bold text-agri-700">
                      {formatInr(Number(inc.amount_inr))}
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => openEdit(inc)}
                          className="rounded-lg p-1.5 text-slate-600 hover:bg-surface-muted"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(inc.id)}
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
