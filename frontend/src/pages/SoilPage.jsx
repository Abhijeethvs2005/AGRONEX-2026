import {
  AlertCircle,
  BookOpen,
  FileSpreadsheet,
  Info,
  Layers,
  Loader2,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatusBadge } from "../components/StatusBadge";
import { listFarms } from "../services/farmService";
import {
  createSoilRecord,
  deleteSoilRecord,
  fetchSoilReference,
  listSoilRecords,
} from "../services/soilService";

const EMPTY_SOIL_FORM = {
  farm_id: "",
  sample_date: new Date().toISOString().slice(0, 10),
  soil_health_card_number: "",
  lab_source: "",
  ph_level: "",
  ec_ds_m: "",
  organic_carbon_pct: "",
  nitrogen_kg_ha: "",
  phosphorus_kg_ha: "",
  potassium_kg_ha: "",
  moisture_pct: "",
  sulphur_ppm: "",
  zinc_ppm: "",
  iron_ppm: "",
  boron_ppm: "",
  copper_ppm: "",
  manganese_ppm: "",
  recommendations: "",
};

const toNumOrNull = (val) => (val !== "" && val !== null && val !== undefined ? Number(val) : null);

export function SoilPage() {
  const [farms, setFarms] = useState([]);
  const [selectedFarmFilter, setSelectedFarmFilter] = useState("");
  const [records, setRecords] = useState([]);
  const [reference, setReference] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_SOIL_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadSoilData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, recRes, refRes] = await Promise.all([
        listFarms(),
        listSoilRecords(selectedFarmFilter ? { farm_id: selectedFarmFilter } : {}),
        fetchSoilReference(),
      ]);
      const farmList = farmsRes.items || [];
      setFarms(farmList);
      setRecords(recRes.items || []);
      setReference(refRes);
      setForm((prev) => ({
        ...prev,
        farm_id: prev.farm_id || farmList[0]?.id || "",
      }));
    } catch (err) {
      setError(err?.message || "Failed to load soil intelligence records.");
    } finally {
      setLoading(false);
    }
  }, [selectedFarmFilter]);

  useEffect(() => {
    loadSoilData();
  }, [loadSoilData]);

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");
    if (!form.farm_id) {
      setFormError("Select a farm parcel first.");
      return;
    }

    const payload = {
      farm_id: form.farm_id,
      sample_date: form.sample_date,
      soil_health_card_number: form.soil_health_card_number.trim() || null,
      lab_source: form.lab_source.trim() || null,
      ph_level: toNumOrNull(form.ph_level),
      ec_ds_m: toNumOrNull(form.ec_ds_m),
      organic_carbon_pct: toNumOrNull(form.organic_carbon_pct),
      nitrogen_kg_ha: toNumOrNull(form.nitrogen_kg_ha),
      phosphorus_kg_ha: toNumOrNull(form.phosphorus_kg_ha),
      potassium_kg_ha: toNumOrNull(form.potassium_kg_ha),
      moisture_pct: toNumOrNull(form.moisture_pct),
      micronutrients: {
        sulphur_ppm: toNumOrNull(form.sulphur_ppm),
        zinc_ppm: toNumOrNull(form.zinc_ppm),
        iron_ppm: toNumOrNull(form.iron_ppm),
        boron_ppm: toNumOrNull(form.boron_ppm),
        copper_ppm: toNumOrNull(form.copper_ppm),
        manganese_ppm: toNumOrNull(form.manganese_ppm),
      },
      recommendations: form.recommendations.trim() || null,
    };

    setSaving(true);
    try {
      await createSoilRecord(payload);
      setShowForm(false);
      setForm({ ...EMPTY_SOIL_FORM, farm_id: form.farm_id });
      await loadSoilData();
    } catch (err) {
      setFormError(err?.message || "Unable to save soil test record.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (recordId) => {
    if (!window.confirm("Delete this soil test record?")) return;
    try {
      await deleteSoilRecord(recordId);
      await loadSoilData();
    } catch (err) {
      setError(err?.message || "Unable to delete soil record.");
    }
  };

  const latest = records[0] || null;
  const npkChartData = latest
    ? [
        { name: "Nitrogen (N)", value: Number(latest.nitrogen_kg_ha || 0) },
        { name: "Phosphorus (P)", value: Number(latest.phosphorus_kg_ha || 0) },
        { name: "Potassium (K)", value: Number(latest.potassium_kg_ha || 0) },
      ]
    : [];

  const trendData = [...records]
    .reverse()
    .map((r) => ({
      date: r.sample_date,
      ph: r.ph_level !== null ? Number(r.ph_level) : null,
      oc: r.organic_carbon_pct !== null ? Number(r.organic_carbon_pct) : null,
    }));

  return (
    <div className="space-y-6">
      {/* Header Controls */}
      <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div>
          <h2 className="font-display text-lg font-bold text-forest-950">
            Soil Intelligence &amp; Soil Health Card Tracker
          </h2>
          <p className="text-xs text-slate-500">
            {reference?.source_attribution ||
              "Interpreted using official ICAR / Soil Health Card critical limits."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Filter soil records by farm"
            value={selectedFarmFilter}
            onChange={(e) => setSelectedFarmFilter(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-semibold text-forest-950"
          >
            <option value="">All Farms</option>
            {farms.map((f) => (
              <option key={f.id} value={f.id}>
                {f.name}
              </option>
            ))}
          </select>

          <button
            type="button"
            disabled={farms.length === 0}
            onClick={() => {
              setFormError("");
              setShowForm((prev) => !prev);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-50"
          >
            <Plus className="h-4 w-4" />
            <span>Add Soil Test</span>
          </button>
        </div>
      </section>

      {reference?.dosage_disclaimer && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-950">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <span>{reference.dosage_disclaimer}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Soil Entry Form */}
      {showForm && (
        <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
          <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
            <h3 className="font-display text-base font-bold text-forest-950">
              Enter Soil Test / Soil Health Card Values
            </h3>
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

          <form onSubmit={handleSave} className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Farm Parcel *</label>
                <select
                  value={form.farm_id}
                  onChange={(e) => setForm((p) => ({ ...p, farm_id: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                >
                  {farms.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Sample Date *</label>
                <input
                  type="date"
                  value={form.sample_date}
                  onChange={(e) => setForm((p) => ({ ...p, sample_date: e.target.value }))}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">SHC Number (Optional)</label>
                <input
                  type="text"
                  value={form.soil_health_card_number}
                  onChange={(e) => setForm((p) => ({ ...p, soil_health_card_number: e.target.value }))}
                  placeholder="e.g., KA-MDY-2026-0142"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Lab / KVK Source</label>
                <input
                  type="text"
                  value={form.lab_source}
                  onChange={(e) => setForm((p) => ({ ...p, lab_source: e.target.value }))}
                  placeholder="e.g., Mandya KVK Soil Lab"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Primary &amp; Physical Parameters
              </p>
              <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-7">
                {[
                  ["ph_level", "pH (0–14)", "0.01"],
                  ["ec_ds_m", "EC (dS/m)", "0.01"],
                  ["organic_carbon_pct", "OC (%)", "0.01"],
                  ["nitrogen_kg_ha", "N (kg/ha)", "0.1"],
                  ["phosphorus_kg_ha", "P (kg/ha)", "0.1"],
                  ["potassium_kg_ha", "K (kg/ha)", "0.1"],
                  ["moisture_pct", "Moisture (%)", "0.1"],
                ].map(([field, label, step]) => (
                  <div key={field}>
                    <label className="block text-[11px] font-semibold text-slate-600">{label}</label>
                    <input
                      type="number"
                      step={step}
                      min="0"
                      value={form[field]}
                      onChange={(e) => setForm((p) => ({ ...p, [field]: e.target.value }))}
                      className="mt-1 w-full rounded-xl border border-border-subtle px-2.5 py-1.5 text-xs"
                    />
                  </div>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                Secondary &amp; Micronutrients (ppm, Optional)
              </p>
              <div className="grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
                {[
                  ["sulphur_ppm", "Sulphur (S)"],
                  ["zinc_ppm", "Zinc (Zn)"],
                  ["iron_ppm", "Iron (Fe)"],
                  ["boron_ppm", "Boron (B)"],
                  ["copper_ppm", "Copper (Cu)"],
                  ["manganese_ppm", "Manganese (Mn)"],
                ].map(([field, label]) => (
                  <div key={field}>
                    <label className="block text-[11px] font-semibold text-slate-600">{label}</label>
                    <input
                      type="number"
                      step="0.01"
                      min="0"
                      value={form[field]}
                      onChange={(e) => setForm((p) => ({ ...p, [field]: e.target.value }))}
                      className="mt-1 w-full rounded-xl border border-border-subtle px-2.5 py-1.5 text-xs"
                    />
                  </div>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Lab Notes / Printed SHC Remarks (Optional)
              </label>
              <input
                type="text"
                value={form.recommendations}
                onChange={(e) => setForm((p) => ({ ...p, recommendations: e.target.value }))}
                placeholder="Transcribe remarks printed on your Soil Health Card"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-xs"
              />
            </div>

            <div className="flex justify-end gap-2">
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
                <span>Save Soil Record</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {loading ? (
        <div className="h-56 animate-pulse rounded-2xl bg-surface-muted" />
      ) : records.length === 0 ? (
        <div className="rounded-2xl border border-border-subtle bg-white p-10 text-center shadow-[var(--shadow-card)]">
          <Layers className="mx-auto h-10 w-10 text-agri-600" />
          <h3 className="mt-3 font-display text-base font-bold text-forest-950">
            No Soil Test Records Yet
          </h3>
          <p className="mt-1 text-xs text-slate-600">
            Record your Soil Health Card values to see SHC interpretations and historical trends.
          </p>
        </div>
      ) : (
        <>
          {/* Latest Soil Interpretation + Charts */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-6">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
                <div>
                  <h3 className="font-display text-base font-bold text-forest-950">
                    Latest SHC Interpretation ({latest.farm_name || "Farm"})
                  </h3>
                  <p className="text-xs text-slate-500">
                    Sample: {latest.sample_date}
                    {latest.soil_health_card_number
                      ? ` • SHC #${latest.soil_health_card_number}`
                      : ""}
                  </p>
                </div>
                <StatusBadge label="SHC Evaluated" tone="success" />
              </div>

              <div className="space-y-2.5 max-h-[380px] overflow-y-auto pr-1">
                {latest.interpretations.map((item) => (
                  <div
                    key={item.parameter}
                    className="rounded-xl border border-border-subtle bg-surface-canvas p-3 text-xs"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-forest-950">
                        {item.label}: {item.value} {item.unit}
                      </span>
                      <StatusBadge label={item.rating} tone={item.tone} />
                    </div>
                    <p className="mt-1 text-[11px] text-slate-600">
                      {item.explanation} ({item.reference_range})
                    </p>
                  </div>
                ))}
              </div>
            </section>

            <section className="space-y-6 lg:col-span-6">
              <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
                <h3 className="font-display text-sm font-bold text-forest-950">
                  Latest Macronutrients (kg/ha)
                </h3>
                <div className="mt-3 h-44 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={npkChartData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="value" fill="#15803d" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
                <h3 className="font-display text-sm font-bold text-forest-950">
                  Historical Soil pH &amp; Organic Carbon (%)
                </h3>
                <div className="mt-3 h-44 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendData} margin={{ top: 8, right: 8, left: -15, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="ph" name="pH" stroke="#15803d" strokeWidth={2} />
                      <Line type="monotone" dataKey="oc" name="Organic Carbon (%)" stroke="#d97706" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </section>
          </div>

          {/* Historical Records Table */}
          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="mb-3 flex items-center gap-2">
              <FileSpreadsheet className="h-4 w-4 text-agri-700" />
              <h3 className="font-display text-base font-bold text-forest-950">
                Historical Soil Records ({records.length})
              </h3>
            </div>

            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
                <thead>
                  <tr className="text-[11px] font-bold uppercase text-slate-500">
                    <th className="py-2 pr-3">Date &amp; Farm</th>
                    <th className="py-2 pr-3">pH</th>
                    <th className="py-2 pr-3">EC</th>
                    <th className="py-2 pr-3">OC%</th>
                    <th className="py-2 pr-3">N / P / K (kg/ha)</th>
                    <th className="py-2 pr-3">Micronutrients (ppm)</th>
                    <th className="py-2 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border-subtle">
                  {records.map((rec) => {
                    const microEntries = rec.micronutrients
                      ? Object.entries(rec.micronutrients).map(
                          ([k, v]) => `${k.replace("_ppm", "").toUpperCase()}: ${v}`,
                        )
                      : [];
                    return (
                      <tr key={rec.id}>
                        <td className="py-2.5 pr-3">
                          <p className="font-semibold text-forest-950">{rec.sample_date}</p>
                          <p className="text-[11px] text-slate-500">
                            {rec.farm_name || "Farm"}
                            {rec.lab_source ? ` • ${rec.lab_source}` : ""}
                          </p>
                        </td>
                        <td className="py-2.5 pr-3">{rec.ph_level ?? "-"}</td>
                        <td className="py-2.5 pr-3">{rec.ec_ds_m ?? "-"}</td>
                        <td className="py-2.5 pr-3">{rec.organic_carbon_pct ?? "-"}</td>
                        <td className="py-2.5 pr-3">
                          {rec.nitrogen_kg_ha ?? "-"} / {rec.phosphorus_kg_ha ?? "-"} /{" "}
                          {rec.potassium_kg_ha ?? "-"}
                        </td>
                        <td className="py-2.5 pr-3 text-[11px] text-slate-600">
                          {microEntries.length > 0 ? microEntries.join(", ") : "-"}
                        </td>
                        <td className="py-2.5 text-right">
                          <button
                            type="button"
                            onClick={() => handleDelete(rec.id)}
                            className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}

      {/* Official Reference Range Table */}
      {reference && (
        <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <div className="mb-3 flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-agri-700" />
            <h3 className="font-display text-sm font-bold text-forest-950">
              Soil Health Card Critical Limits Reference ({reference.source_attribution})
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold uppercase text-slate-500">
                  <th className="py-2 pr-3">Parameter</th>
                  <th className="py-2 pr-3">Unit</th>
                  <th className="py-2 pr-3">Low / Deficient</th>
                  <th className="py-2 pr-3">Normal / Medium</th>
                  <th className="py-2">High / Excess</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {reference.rows.map((row) => (
                  <tr key={row.parameter}>
                    <td className="py-2 pr-3 font-semibold text-forest-950">{row.parameter}</td>
                    <td className="py-2 pr-3 text-slate-500">{row.unit}</td>
                    <td className="py-2 pr-3 text-amber-800">{row.low_or_deficient}</td>
                    <td className="py-2 pr-3 text-agri-700">{row.medium_or_normal}</td>
                    <td className="py-2 text-slate-600">{row.high_or_excess}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
