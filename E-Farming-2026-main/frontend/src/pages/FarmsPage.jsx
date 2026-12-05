import {
  AlertCircle,
  Droplets,
  Edit3,
  Eye,
  LandPlot,
  Layers,
  Loader2,
  MapPin,
  Plus,
  Sprout,
  Trash2,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import {
  AREA_UNITS,
  IRRIGATION_TYPES,
  KARNATAKA_DISTRICTS,
  SOIL_TYPES,
} from "../config/karnatakaOptions";
import { listCrops } from "../services/cropService";
import {
  createFarm,
  deleteFarm,
  listFarms,
  updateFarm,
} from "../services/farmService";

const EMPTY_FORM = {
  name: "",
  land_area: "",
  area_unit: "acres",
  location: "",
  district: "Mandya",
  taluk: "",
  village: "",
  survey_number: "",
  soil_type: "",
  irrigation_type: "rainfed",
  latitude: "",
  longitude: "",
  is_active: true,
};

export function FarmsPage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmRes, cropRes] = await Promise.all([listFarms(), listCrops()]);
      setFarms(farmRes.items || []);
      setCrops(cropRes.items || []);
    } catch (err) {
      setError(err?.message || "Failed to load farms");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setFormError("");
    setShowForm(true);
  };

  const openEdit = (farm) => {
    setEditingId(farm.id);
    setForm({
      name: farm.name || "",
      land_area: String(farm.land_area || ""),
      area_unit: farm.area_unit || "acres",
      location: farm.location || "",
      district: farm.district || "Mandya",
      taluk: farm.taluk || "",
      village: farm.village || "",
      survey_number: farm.survey_number || "",
      soil_type: farm.soil_type || "",
      irrigation_type: farm.irrigation_type || "rainfed",
      latitude: farm.latitude !== null && farm.latitude !== undefined ? String(farm.latitude) : "",
      longitude: farm.longitude !== null && farm.longitude !== undefined ? String(farm.longitude) : "",
      is_active: Boolean(farm.is_active),
    });
    setFormError("");
    setShowForm(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");

    if (form.name.trim().length < 2 || form.location.trim().length < 2) {
      setFormError("Farm name and location must each be at least 2 characters.");
      return;
    }
    const areaNum = Number(form.land_area);
    if (!form.land_area || Number.isNaN(areaNum) || areaNum <= 0) {
      setFormError("Land area must be greater than 0.");
      return;
    }
    const hasLat = form.latitude.trim() !== "";
    const hasLng = form.longitude.trim() !== "";
    if (hasLat !== hasLng) {
      setFormError("Provide both latitude and longitude, or leave both empty.");
      return;
    }

    const payload = {
      name: form.name.trim(),
      land_area: areaNum,
      area_unit: form.area_unit,
      location: form.location.trim(),
      district: form.district.trim(),
      taluk: form.taluk.trim() || form.district.trim(),
      village: form.village.trim() || null,
      survey_number: form.survey_number.trim() || null,
      soil_type: form.soil_type || null,
      irrigation_type: form.irrigation_type,
      latitude: hasLat ? Number(form.latitude) : null,
      longitude: hasLng ? Number(form.longitude) : null,
      ...(editingId ? { is_active: form.is_active } : {}),
    };

    setSaving(true);
    try {
      if (editingId) {
        await updateFarm(editingId, payload);
      } else {
        await createFarm(payload);
      }
      setShowForm(false);
      await loadAll();
    } catch (err) {
      setFormError(err?.message || "Unable to save farm.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (farm) => {
    if (!window.confirm(`Delete "${farm.name}" and its associated crop records?`)) {
      return;
    }
    setDeletingId(farm.id);
    try {
      await deleteFarm(farm.id);
      await loadAll();
    } catch (err) {
      setError(err?.message || "Unable to delete farm.");
    } finally {
      setDeletingId(null);
    }
  };

  const totalAcres = farms.reduce(
    (sum, farm) => sum + Number(farm.area_acres || 0),
    0,
  );

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap items-center gap-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Total Parcels
            </p>
            <p className="font-display text-2xl font-extrabold text-forest-950">
              {farms.length}
            </p>
          </div>
          <div className="h-9 w-px bg-border-subtle hidden sm:block" />
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Standardized Land Area
            </p>
            <p className="font-display text-2xl font-extrabold text-agri-700">
              {totalAcres.toFixed(2)} Acres
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={openCreate}
          className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-forest-800"
        >
          <Plus className="h-4 w-4" />
          <span>Add New Farm</span>
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
        >
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {/* Create / Edit Farm Form Panel */}
      {showForm && (
        <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
          <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
            <h2 className="font-display text-base font-bold text-forest-950">
              {editingId ? "Edit Farm Parcel" : "Add New Farm Parcel"}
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
            <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
              {formError}
            </div>
          )}

          <form onSubmit={handleSave} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div className="sm:col-span-2 lg:col-span-1">
              <label className="block text-xs font-semibold text-slate-700">
                Farm Name *
              </label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                placeholder="e.g., Cauvery North Plot"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Land Area *
              </label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                value={form.land_area}
                onChange={(e) => setForm((f) => ({ ...f, land_area: e.target.value }))}
                placeholder="e.g., 2.5"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Area Unit *
              </label>
              <select
                value={form.area_unit}
                onChange={(e) => setForm((f) => ({ ...f, area_unit: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {AREA_UNITS.map((u) => (
                  <option key={u.value} value={u.value}>
                    {u.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-2 lg:col-span-2">
              <label className="block text-xs font-semibold text-slate-700">
                Location / Landmark *
              </label>
              <input
                type="text"
                value={form.location}
                onChange={(e) => setForm((f) => ({ ...f, location: e.target.value }))}
                placeholder="e.g., Kiragavalu Main Road, Malavalli"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Survey Number (Optional)
              </label>
              <input
                type="text"
                value={form.survey_number}
                onChange={(e) => setForm((f) => ({ ...f, survey_number: e.target.value }))}
                placeholder="e.g., 142/2A"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                District *
              </label>
              <select
                value={form.district}
                onChange={(e) => setForm((f) => ({ ...f, district: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {KARNATAKA_DISTRICTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Taluk
              </label>
              <input
                type="text"
                value={form.taluk}
                onChange={(e) => setForm((f) => ({ ...f, taluk: e.target.value }))}
                placeholder="e.g., Malavalli"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Village (Optional)
              </label>
              <input
                type="text"
                value={form.village}
                onChange={(e) => setForm((f) => ({ ...f, village: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Soil Type (If Known)
              </label>
              <select
                value={form.soil_type}
                onChange={(e) => setForm((f) => ({ ...f, soil_type: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                <option value="">Not sure</option>
                {SOIL_TYPES.filter(Boolean).map((soil) => (
                  <option key={soil} value={soil}>
                    {soil}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Irrigation Type *
              </label>
              <select
                value={form.irrigation_type}
                onChange={(e) =>
                  setForm((f) => ({ ...f, irrigation_type: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {IRRIGATION_TYPES.map((irr) => (
                  <option key={irr.value} value={irr.value}>
                    {irr.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Latitude
                </label>
                <input
                  type="number"
                  step="0.000001"
                  value={form.latitude}
                  onChange={(e) => setForm((f) => ({ ...f, latitude: e.target.value }))}
                  placeholder="12.5218"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-2.5 py-2 text-sm outline-none focus:border-agri-600"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Longitude
                </label>
                <input
                  type="number"
                  step="0.000001"
                  value={form.longitude}
                  onChange={(e) => setForm((f) => ({ ...f, longitude: e.target.value }))}
                  placeholder="76.8951"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-2.5 py-2 text-sm outline-none focus:border-agri-600"
                />
              </div>
            </div>

            <div className="sm:col-span-2 lg:col-span-3 flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="rounded-xl border border-border-subtle px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-surface-muted"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-5 py-2 text-sm font-semibold text-white hover:bg-forest-800 disabled:opacity-60"
              >
                {saving && <Loader2 className="h-4 w-4 animate-spin" />}
                <span>{editingId ? "Update Farm" : "Save Farm"}</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Farms Grid */}
      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-48 animate-pulse rounded-2xl bg-surface-muted" />
          ))}
        </div>
      ) : farms.length === 0 ? (
        <div className="rounded-2xl border border-border-subtle bg-white p-10 text-center shadow-[var(--shadow-card)]">
          <LandPlot className="mx-auto h-10 w-10 text-agri-600" />
          <h3 className="mt-3 font-display text-lg font-bold text-forest-950">
            No farms added yet
          </h3>
          <p className="mt-1 text-sm text-slate-600">
            Add your first land parcel to start planning crops and tracking
            field activities.
          </p>
          <button
            type="button"
            onClick={openCreate}
            className="mt-4 inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-sm font-semibold text-white hover:bg-forest-800"
          >
            <Plus className="h-4 w-4" />
            <span>Add First Farm</span>
          </button>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {farms.map((farm) => {
            const farmCrops = crops.filter((c) => c.farm_id === farm.id);
            const activeCrops = farmCrops.filter((c) => c.status === "active");

            return (
              <article
                key={farm.id}
                className="flex flex-col justify-between rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] transition hover:shadow-[var(--shadow-card-hover)]"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h3 className="font-display text-base font-bold text-forest-950">
                        {farm.name}
                      </h3>
                      <p className="mt-0.5 inline-flex items-center gap-1 text-xs text-slate-500">
                        <MapPin className="h-3.5 w-3.5 text-agri-600" />
                        <span>
                          {farm.district}, {farm.taluk}
                        </span>
                      </p>
                    </div>
                    <StatusBadge
                      label={`${Number(farm.land_area)} ${farm.area_unit}`}
                      tone="success"
                    />
                  </div>

                  <p className="mt-3 text-xs text-slate-600">
                    {farm.location || "No landmark recorded"}
                  </p>

                  <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                    <div className="rounded-xl bg-surface-canvas p-2.5">
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
                        <Droplets className="h-3 w-3 text-sky-600" />
                        Irrigation
                      </span>
                      <p className="mt-0.5 font-semibold capitalize text-forest-950">
                        {farm.irrigation_type}
                      </p>
                    </div>
                    <div className="rounded-xl bg-surface-canvas p-2.5">
                      <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
                        <Layers className="h-3 w-3 text-amber-700" />
                        Soil
                      </span>
                      <p className="mt-0.5 truncate font-semibold text-forest-950">
                        {farm.soil_type || "Unspecified"}
                      </p>
                    </div>
                  </div>
                </div>

                <div className="mt-5 flex items-center justify-between border-t border-border-subtle pt-3.5">
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-600">
                    <Sprout className="h-3.5 w-3.5 text-agri-600" />
                    {activeCrops.length} active crop{activeCrops.length === 1 ? "" : "s"}
                  </span>

                  <div className="flex items-center gap-1.5">
                    <Link
                      to={`/farms/${farm.id}`}
                      title="View farm details"
                      className="inline-flex items-center gap-1 rounded-lg border border-border-subtle px-2.5 py-1.5 text-xs font-semibold text-forest-900 hover:bg-agri-50"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      <span>Details</span>
                    </Link>
                    <button
                      type="button"
                      onClick={() => openEdit(farm)}
                      title="Edit farm"
                      className="rounded-lg border border-border-subtle p-1.5 text-slate-600 hover:bg-surface-muted"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      disabled={deletingId === farm.id}
                      onClick={() => handleDelete(farm)}
                      title="Delete farm"
                      className="rounded-lg border border-rose-200 p-1.5 text-rose-600 hover:bg-rose-50 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
