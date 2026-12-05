import {
  AlertCircle,
  BarChart3,
  CheckCircle2,
  Edit3,
  Info,
  Loader2,
  Plus,
  Search,
  Trash2,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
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
  { value: "harvest_income", label: "Harvest Income" },
  { value: "byproduct", label: "Harvest Byproduct" },
  { value: "subsidy", label: "Government Subsidy" },
  { value: "fpo_dividend", label: "FPO Dividend" },
  { value: "other", label: "Other Agricultural Income" },
];

const UNITS = [
  { value: "quintal", label: "Quintal (100 kg)" },
  { value: "kg", label: "Kilogram (kg)" },
  { value: "tonne", label: "Tonne" },
  { value: "bag", label: "Bag" },
  { value: "crate", label: "Crate" },
  { value: "piece", label: "Piece" },
  { value: "litre", label: "Litre" },
  { value: "dozen", label: "Dozen" },
  { value: "other", label: "Other Unit" },
];

const PAYMENT_STATUSES = [
  { value: "received", label: "Received (Paid)" },
  { value: "pending", label: "Pending Payment" },
  { value: "partial", label: "Partially Received" },
];

const PAYMENT_MODES = [
  { value: "", label: "Unspecified" },
  { value: "cash", label: "Cash" },
  { value: "upi", label: "UPI" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "cheque", label: "Cheque" },
  { value: "credit", label: "Credit" },
];

const SEASONS = ["Kharif", "Rabi", "Summer", "Perennial", "Whole Year"];

const EMPTY_FORM = {
  farm_id: "",
  crop_id: "",
  crop_name_text: "",
  season: "",
  source_type: "crop_sale",
  description: "",
  quantity: "",
  unit: "quintal",
  price_per_unit_inr: "",
  amount_inr: "",
  payment_status: "received",
  received_amount_inr: "",
  payment_mode: "",
  buyer_or_mandi: "",
  income_date: new Date().toISOString().slice(0, 10),
  notes: "",
};

export function IncomePage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [incomeData, setIncomeData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");

  // Filters
  const [searchText, setSearchText] = useState("");
  const [filterFarmId, setFilterFarmId] = useState("");
  const [filterCropId, setFilterCropId] = useState("");
  const [filterSource, setFilterSource] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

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
          search: searchText.trim() || undefined,
          farm_id: filterFarmId || undefined,
          crop_id: filterCropId || undefined,
          source_type: filterSource || undefined,
          payment_status: filterStatus || undefined,
          from_date: fromDate || undefined,
          to_date: toDate || undefined,
        }),
      ]);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);
      setIncomeData(incRes);
    } catch (err) {
      setError(err?.message || "Failed to load income records.");
    } finally {
      setLoading(false);
    }
  }, [searchText, filterFarmId, filterCropId, filterSource, filterStatus, fromDate, toDate]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleQtyOrRateChange = (field, val) => {
    setForm((prev) => {
      const next = { ...prev, [field]: val };
      const q = Number(next.quantity);
      const r = Number(next.price_per_unit_inr);
      if (
        next.quantity !== "" &&
        next.price_per_unit_inr !== "" &&
        !Number.isNaN(q) &&
        !Number.isNaN(r) &&
        q > 0 &&
        r > 0
      ) {
        next.amount_inr = (q * r).toFixed(2);
      }
      return next;
    });
  };

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setSuccessMsg("");
    setShowForm(true);
  };

  const openEdit = (inc) => {
    setEditingId(inc.id);
    setForm({
      farm_id: inc.farm_id || "",
      crop_id: inc.crop_id || "",
      crop_name_text: inc.crop_name_text || "",
      season: inc.season || "",
      source_type: inc.source_type,
      description: inc.description,
      quantity: inc.quantity !== null && inc.quantity !== undefined ? String(inc.quantity) : "",
      unit: inc.unit || "quintal",
      price_per_unit_inr:
        inc.price_per_unit_inr !== null && inc.price_per_unit_inr !== undefined
          ? String(inc.price_per_unit_inr)
          : "",
      amount_inr: String(inc.amount_inr),
      payment_status: inc.payment_status || "received",
      received_amount_inr:
        inc.received_amount_inr !== null && inc.received_amount_inr !== undefined
          ? String(inc.received_amount_inr)
          : "",
      payment_mode: inc.payment_mode || "",
      buyer_or_mandi: inc.buyer_or_mandi || "",
      income_date: inc.income_date,
      notes: inc.notes || "",
    });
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
      setFormError("Total sale amount must be greater than ₹0.");
      return;
    }

    let partialReceived = null;
    if (form.payment_status === "partial") {
      partialReceived = Number(form.received_amount_inr);
      if (form.received_amount_inr === "" || Number.isNaN(partialReceived) || partialReceived < 0 || partialReceived > amt) {
        setFormError("Partial received amount must be between ₹0 and Total Sale Amount.");
        return;
      }
    }

    const payload = {
      farm_id: form.farm_id || null,
      crop_id: form.crop_id || null,
      crop_name_text: form.crop_name_text.trim() || null,
      season: form.season || null,
      source_type: form.source_type,
      description: form.description.trim(),
      quantity: form.quantity !== "" ? Number(form.quantity) : null,
      unit: form.quantity !== "" ? form.unit || "quintal" : null,
      price_per_unit_inr: form.price_per_unit_inr !== "" ? Number(form.price_per_unit_inr) : null,
      amount_inr: amt,
      payment_status: form.payment_status,
      received_amount_inr: partialReceived,
      payment_mode: form.payment_mode || null,
      buyer_or_mandi: form.buyer_or_mandi.trim() || null,
      income_date: form.income_date,
      notes: form.notes.trim() || null,
    };

    setSaving(true);
    try {
      if (editingId) {
        await updateIncome(editingId, payload);
      } else {
        await createIncome(payload);
      }
      setShowForm(false);
      setSuccessMsg(
        editingId
          ? "Income record updated across Farm Finance & Reports."
          : "Income recorded and synced with Farm Finance & Reports.",
      );
      await loadData();
    } catch (err) {
      setFormError(err?.message || "Unable to save income record.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this income record? Farm Finance and Report totals will recalculate.")) return;
    setSuccessMsg("");
    try {
      await deleteIncome(id);
      setSuccessMsg("Income record deleted.");
      await loadData();
    } catch (err) {
      setError(err?.message || "Unable to delete income record.");
    }
  };

  const records = incomeData?.items || [];

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Total Recorded Income</p>
          <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
            {formatInr(Number(incomeData?.total_amount_inr || 0))}
          </p>
          <p className="mt-1 text-xs text-slate-500">{records.length} transactions</p>
        </div>

        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Cash Received</p>
          <p className="mt-2 font-display text-2xl font-extrabold text-agri-700">
            {formatInr(Number(incomeData?.received_amount_inr || 0))}
          </p>
          <p className="mt-1 text-xs text-slate-500">Cleared payments</p>
        </div>

        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Pending Receivables</p>
          <p className="mt-2 font-display text-2xl font-extrabold text-amber-700">
            {formatInr(Number(incomeData?.pending_amount_inr || 0))}
          </p>
          <p className="mt-1 text-xs text-slate-500">Awaiting buyer settlement</p>
        </div>

        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Current Month</p>
          <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
            {formatInr(Number(incomeData?.current_month_inr || 0))}
          </p>
          <p className="mt-1 text-xs text-slate-500">Recorded this month</p>
        </div>

        <div className="flex flex-col justify-between rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">Add Sale / Harvest</p>
          <button
            type="button"
            onClick={openCreate}
            className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white hover:bg-forest-800"
          >
            <Plus className="h-4 w-4" />
            <span>Record Income</span>
          </button>
        </div>
      </section>

      <div className="flex items-start gap-2.5 rounded-2xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-xs text-sky-950">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
        <span>
          Total Sale Amount is calculated automatically as <strong>Quantity &times; Price per Unit</strong>. Pending payments are tracked separately under Pending Receivables and excluded from Cash Received.
        </span>
      </div>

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
            placeholder="Search crop, buyer/mandi, notes..."
            className="w-full rounded-xl border border-border-subtle bg-surface-canvas py-2 pl-8 pr-3 text-xs"
          />
        </div>

        <select
          aria-label="Filter income by source"
          value={filterSource}
          onChange={(e) => setFilterSource(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
        >
          <option value="">All Income Types</option>
          {SOURCE_TYPES.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter income by payment status"
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
          className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium"
        >
          <option value="">All Payment Statuses</option>
          {PAYMENT_STATUSES.map((p) => (
            <option key={p.value} value={p.value}>
              {p.label}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter income by crop"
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

        <div className="flex gap-2">
          <input
            type="date"
            value={fromDate}
            onChange={(e) => setFromDate(e.target.value)}
            className="w-full rounded-xl border border-border-subtle bg-surface-canvas px-2 py-2 text-xs"
          />
          <input
            type="date"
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
              <label className="block text-xs font-semibold text-slate-700">Income Type *</label>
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
              <label className="block text-xs font-semibold text-slate-700">Registered Crop (Optional)</label>
              <select
                value={form.crop_id}
                onChange={(e) => setForm((p) => ({ ...p, crop_id: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                <option value="">None / Custom Crop Name</option>
                {crops.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.crop_name} ({c.season})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Crop Name (if not listed)</label>
              <input
                type="text"
                value={form.crop_name_text}
                onChange={(e) => setForm((p) => ({ ...p, crop_name_text: e.target.value }))}
                placeholder="e.g., Arecanut, Paddy, Maize"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Quantity Sold</label>
              <input
                type="number"
                step="0.001"
                min="0"
                value={form.quantity}
                onChange={(e) => handleQtyOrRateChange("quantity", e.target.value)}
                placeholder="e.g., 12"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Unit</label>
              <select
                value={form.unit}
                onChange={(e) => setForm((p) => ({ ...p, unit: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                {UNITS.map((u) => (
                  <option key={u.value} value={u.value}>
                    {u.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Price per Unit (INR)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={form.price_per_unit_inr}
                onChange={(e) => handleQtyOrRateChange("price_per_unit_inr", e.target.value)}
                placeholder="e.g., 2400"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Total Sale Amount (INR) *</label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={form.amount_inr}
                onChange={(e) => setForm((p) => ({ ...p, amount_inr: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm font-semibold"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Sale Date *</label>
              <input
                type="date"
                value={form.income_date}
                onChange={(e) => setForm((p) => ({ ...p, income_date: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Buyer / Market Name</label>
              <input
                type="text"
                value={form.buyer_or_mandi}
                onChange={(e) => setForm((p) => ({ ...p, buyer_or_mandi: e.target.value }))}
                placeholder="e.g., Shivamogga APMC"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Payment Status *</label>
              <select
                value={form.payment_status}
                onChange={(e) => setForm((p) => ({ ...p, payment_status: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
              >
                {PAYMENT_STATUSES.map((p) => (
                  <option key={p.value} value={p.value}>
                    {p.label}
                  </option>
                ))}
              </select>
            </div>

            {form.payment_status === "partial" && (
              <div>
                <label className="block text-xs font-semibold text-slate-700">Cash Received So Far (INR) *</label>
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  value={form.received_amount_inr}
                  onChange={(e) => setForm((p) => ({ ...p, received_amount_inr: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                />
              </div>
            )}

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
              <label className="block text-xs font-semibold text-slate-700">Farm (Optional)</label>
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

            <div className="sm:col-span-2 lg:col-span-3">
              <label className="block text-xs font-semibold text-slate-700">Notes (Optional)</label>
              <input
                type="text"
                value={form.notes}
                onChange={(e) => setForm((p) => ({ ...p, notes: e.target.value }))}
                placeholder="Grade, moisture level, receipt reference..."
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
                <span>{editingId ? "Update Income" : "Save Income"}</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Income Analytics Charts */}
      {incomeData && (incomeData.by_crop?.length > 0 || incomeData.monthly_trends?.length > 0) && (
        <div className="grid gap-6 lg:grid-cols-12">
          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
            <h3 className="font-display text-sm font-bold text-forest-950">Crop-Wise Income</h3>
            <div className="mt-3 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={incomeData.by_crop.map((c) => ({
                    name: c.label,
                    amount: Number(c.amount_inr),
                  }))}
                  margin={{ top: 6, right: 6, left: -10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => formatInr(v)} />
                  <Bar dataKey="amount" name="Recorded Income" fill="#16a34a" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>

          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
            <h3 className="font-display text-sm font-bold text-forest-950">Monthly Income vs Cash Received</h3>
            <div className="mt-3 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={incomeData.monthly_trends.map((m) => ({
                    month: m.month,
                    recorded: Number(m.income_inr),
                    received: Number(m.received_income_inr),
                  }))}
                  margin={{ top: 6, right: 6, left: -10, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                  <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => formatInr(v)} />
                  <Legend />
                  <Bar dataKey="recorded" name="Total Recorded" fill="#16a34a" radius={[5, 5, 0, 0]} />
                  <Bar dataKey="received" name="Cash Received" fill="#174431" radius={[5, 5, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
        </div>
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
          <p className="py-10 text-center text-xs text-slate-500">
            No income records match your filters. Click &ldquo;Record Income&rdquo; to add a crop sale or harvest receipt.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-2 pr-3">Date</th>
                  <th className="py-2 pr-3">Type &amp; Status</th>
                  <th className="py-2 pr-3">Description &amp; Quantity</th>
                  <th className="py-2 pr-3">Crop / Buyer</th>
                  <th className="py-2 pr-3">Total / Received</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {records.map((inc) => (
                  <tr key={inc.id}>
                    <td className="py-2.5 pr-3 text-slate-600">{inc.income_date}</td>
                    <td className="py-2.5 pr-3">
                      <div className="flex flex-col gap-1">
                        <StatusBadge label={inc.source_type.replace("_", " ")} tone="neutral" />
                        <StatusBadge
                          label={inc.payment_status}
                          tone={
                            inc.payment_status === "received"
                              ? "success"
                              : inc.payment_status === "pending"
                                ? "warning"
                                : "neutral"
                          }
                        />
                      </div>
                    </td>
                    <td className="py-2.5 pr-3">
                      <p className="font-semibold text-forest-950">{inc.description}</p>
                      {inc.quantity !== null && inc.quantity !== undefined && (
                        <p className="text-[11px] text-slate-500">
                          {inc.quantity} {inc.unit || "unit"}
                          {inc.price_per_unit_inr ? ` @ ${formatInr(Number(inc.price_per_unit_inr))}/${inc.unit || "unit"}` : ""}
                        </p>
                      )}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      <p className="font-medium text-forest-950">{inc.crop_name || "General"}</p>
                      <p className="text-[11px] text-slate-500">{inc.buyer_or_mandi || "Direct buyer"}</p>
                    </td>
                    <td className="py-2.5 pr-3">
                      <p className="font-display font-bold text-agri-700">
                        {formatInr(Number(inc.amount_inr))}
                      </p>
                      {Number(inc.pending_amount_inr) > 0 && (
                        <p className="text-[11px] text-amber-700">
                          Pending: {formatInr(Number(inc.pending_amount_inr))}
                        </p>
                      )}
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          type="button"
                          onClick={() => openEdit(inc)}
                          title="Edit income"
                          className="rounded-lg p-1.5 text-slate-600 hover:bg-surface-muted"
                        >
                          <Edit3 className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(inc.id)}
                          title="Delete income"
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
