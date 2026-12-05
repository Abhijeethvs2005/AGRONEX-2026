import {
  AlertCircle,
  ArrowLeft,
  Calendar,
  Droplets,
  Info,
  LandPlot,
  Layers,
  Loader2,
  MapPin,
  Plus,
  Sprout,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import {
  createCrop,
  fetchCropCatalog,
  listCrops,
  updateCrop,
} from "../services/cropService";
import { getFarmById } from "../services/farmService";

export function FarmDetailPage() {
  const { farmId } = useParams();

  const [farm, setFarm] = useState(null);
  const [crops, setCrops] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [catalogLimitation, setCatalogLimitation] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [showAddCrop, setShowAddCrop] = useState(false);
  const [cropForm, setCropForm] = useState({
    crop_name: "Arecanut",
    custom_crop_name: "",
    variety: "",
    custom_variety: "",
    season: "Perennial",
    sowing_date: new Date().toISOString().slice(0, 10),
    expected_harvest_date: "",
    planted_area_acres: "",
    growth_stage: "Nursery / Planting",
    status: "active",
    notes: "",
  });
  const [savingCrop, setSavingCrop] = useState(false);
  const [cropError, setCropError] = useState("");

  const loadFarmDetails = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmData, cropsRes, catalogRes] = await Promise.all([
        getFarmById(farmId),
        listCrops({ farm_id: farmId }),
        fetchCropCatalog(),
      ]);
      setFarm(farmData);
      setCrops(cropsRes.items || []);
      setCatalog(catalogRes.items || []);
      setCatalogLimitation(catalogRes.limitation_notice || "");
      setCropForm((prev) => ({
        ...prev,
        planted_area_acres: prev.planted_area_acres || String(Number(farmData.area_acres || 1)),
      }));
    } catch (err) {
      setError(err?.message || "Unable to load farm details");
    } finally {
      setLoading(false);
    }
  }, [farmId]);

  useEffect(() => {
    loadFarmDetails();
  }, [loadFarmDetails]);

  const selectedCatalogEntry = catalog.find(
    (item) => item.crop_name === cropForm.crop_name,
  );

  const handleCreateCrop = async (e) => {
    e.preventDefault();
    setCropError("");

    const resolvedCropName =
      cropForm.crop_name === "__custom__"
        ? cropForm.custom_crop_name.trim()
        : cropForm.crop_name;

    const resolvedVariety =
      cropForm.variety === "__custom__"
        ? cropForm.custom_variety.trim()
        : cropForm.variety.trim();

    if (resolvedCropName.length < 2) {
      setCropError("Enter a valid crop name.");
      return;
    }
    const areaNum = Number(cropForm.planted_area_acres);
    if (!cropForm.planted_area_acres || Number.isNaN(areaNum) || areaNum <= 0) {
      setCropError("Planted area must be greater than 0.");
      return;
    }

    setSavingCrop(true);
    try {
      await createCrop({
        farm_id: farmId,
        crop_name: resolvedCropName,
        variety: resolvedVariety || null,
        season: cropForm.season,
        sowing_date: cropForm.sowing_date,
        expected_harvest_date: cropForm.expected_harvest_date || null,
        planted_area_acres: areaNum,
        growth_stage: cropForm.growth_stage.trim() || "sowing",
        status: cropForm.status,
        notes: cropForm.notes.trim() || null,
      });
      setShowAddCrop(false);
      await loadFarmDetails();
    } catch (err) {
      setCropError(err?.message || "Unable to add crop.");
    } finally {
      setSavingCrop(false);
    }
  };

  const handleStatusChange = async (crop, nextStatus) => {
    try {
      await updateCrop(crop.id, {
        crop_name: crop.crop_name,
        variety: crop.variety,
        season: crop.season,
        sowing_date: crop.sowing_date,
        expected_harvest_date: crop.expected_harvest_date,
        actual_harvest_date:
          nextStatus === "harvested"
            ? new Date().toISOString().slice(0, 10)
            : crop.actual_harvest_date,
        planted_area_acres: Number(crop.planted_area_acres),
        growth_stage: crop.growth_stage,
        status: nextStatus,
        expected_yield_quintals: crop.expected_yield_quintals,
        notes: crop.notes,
      });
      await loadFarmDetails();
    } catch (err) {
      setError(err?.message || "Failed to update crop status");
    }
  };

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-36 rounded-2xl bg-surface-muted" />
        <div className="h-64 rounded-2xl bg-surface-muted" />
      </div>
    );
  }

  if (error || !farm) {
    return (
      <div className="rounded-2xl border border-rose-200 bg-white p-8 text-center">
        <AlertCircle className="mx-auto h-8 w-8 text-rose-600" />
        <p className="mt-2 text-sm font-semibold text-slate-900">
          {error || "Farm not found"}
        </p>
        <Link
          to="/farms"
          className="mt-4 inline-flex items-center gap-1.5 rounded-lg bg-forest-900 px-4 py-2 text-xs font-semibold text-white"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to My Farms</span>
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/farms"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-forest-900 hover:underline"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Back to My Farms</span>
        </Link>

        <div className="flex items-center gap-2">
          <Link
            to="/crop-planner"
            className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3.5 py-2 text-xs font-semibold text-forest-900 hover:bg-agri-50"
          >
            <Calendar className="h-3.5 w-3.5" />
            <span>Open Crop Planner</span>
          </Link>
          <button
            type="button"
            onClick={() => setShowAddCrop((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800"
          >
            <Plus className="h-4 w-4" />
            <span>Add Crop</span>
          </button>
        </div>
      </div>

      {/* Farm Metadata Summary */}
      <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h2 className="font-display text-xl font-bold text-forest-950">
              {farm.name}
            </h2>
            <p className="mt-1 inline-flex items-center gap-1.5 text-sm text-slate-600">
              <MapPin className="h-4 w-4 text-agri-600" />
              <span>
                {farm.location} ({farm.district}, {farm.taluk})
              </span>
            </p>
          </div>
          <StatusBadge
            label={`${Number(farm.land_area)} ${farm.area_unit} (${Number(farm.area_acres).toFixed(2)} ac)`}
            tone="success"
          />
        </div>

        <div className="mt-5 grid gap-4 border-t border-border-subtle pt-4 sm:grid-cols-4">
          <div className="rounded-xl bg-surface-canvas p-3">
            <p className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
              <LandPlot className="h-3.5 w-3.5 text-agri-700" />
              Survey No.
            </p>
            <p className="mt-1 text-sm font-semibold text-forest-950">
              {farm.survey_number || "Not recorded"}
            </p>
          </div>
          <div className="rounded-xl bg-surface-canvas p-3">
            <p className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
              <Layers className="h-3.5 w-3.5 text-amber-700" />
              Soil Type
            </p>
            <p className="mt-1 text-sm font-semibold text-forest-950">
              {farm.soil_type || "Unspecified"}
            </p>
          </div>
          <div className="rounded-xl bg-surface-canvas p-3">
            <p className="inline-flex items-center gap-1 text-[11px] font-semibold text-slate-500">
              <Droplets className="h-3.5 w-3.5 text-sky-600" />
              Irrigation
            </p>
            <p className="mt-1 text-sm font-semibold capitalize text-forest-950">
              {farm.irrigation_type}
            </p>
          </div>
          <div className="rounded-xl bg-surface-canvas p-3">
            <p className="text-[11px] font-semibold text-slate-500">
              Coordinates
            </p>
            <p className="mt-1 text-sm font-semibold text-forest-950">
              {farm.latitude && farm.longitude
                ? `${Number(farm.latitude).toFixed(4)}, ${Number(farm.longitude).toFixed(4)}`
                : "Not provided"}
            </p>
          </div>
        </div>
      </section>

      {/* Add Crop Form */}
      {showAddCrop && (
        <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
          <h3 className="font-display text-base font-bold text-forest-950">
            Add Crop to {farm.name}
          </h3>
          {catalogLimitation && (
            <div className="mt-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
              <span>{catalogLimitation}</span>
            </div>
          )}
          {cropError && (
            <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
              {cropError}
            </div>
          )}

          <form onSubmit={handleCreateCrop} className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Priority Crop *
              </label>
              <select
                value={cropForm.crop_name}
                onChange={(e) => {
                  const val = e.target.value;
                  const entry = catalog.find((c) => c.crop_name === val);
                  setCropForm((prev) => ({
                    ...prev,
                    crop_name: val,
                    variety: "",
                    season: entry?.recommended_seasons?.[0] || "Kharif",
                    growth_stage: entry?.lifecycle_stages?.[0] || "Sowing",
                  }));
                }}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {catalog.map((c) => (
                  <option key={c.crop_name} value={c.crop_name}>
                    {c.crop_name}
                  </option>
                ))}
                <option value="__custom__">Other / Custom Crop</option>
              </select>
            </div>

            {cropForm.crop_name === "__custom__" && (
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Custom Crop Name *
                </label>
                <input
                  type="text"
                  value={cropForm.custom_crop_name}
                  onChange={(e) =>
                    setCropForm((p) => ({ ...p, custom_crop_name: e.target.value }))
                  }
                  placeholder="e.g., Finger Millet (Ragi)"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Variety (ICAR / UAS Verified where available)
              </label>
              {selectedCatalogEntry ? (
                <select
                  value={cropForm.variety}
                  onChange={(e) =>
                    setCropForm((p) => ({ ...p, variety: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
                >
                  <option value="">Unspecified</option>
                  {selectedCatalogEntry.recommended_varieties.map((v) => (
                    <option key={v} value={v}>
                      {v}
                    </option>
                  ))}
                  <option value="__custom__">Other / Local Variety</option>
                </select>
              ) : (
                <input
                  type="text"
                  value={cropForm.custom_variety}
                  onChange={(e) =>
                    setCropForm((p) => ({
                      ...p,
                      variety: "__custom__",
                      custom_variety: e.target.value,
                    }))
                  }
                  placeholder="Optional variety"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
                />
              )}
            </div>

            {cropForm.variety === "__custom__" && selectedCatalogEntry && (
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Custom Variety Name
                </label>
                <input
                  type="text"
                  value={cropForm.custom_variety}
                  onChange={(e) =>
                    setCropForm((p) => ({ ...p, custom_variety: e.target.value }))
                  }
                  placeholder="Local selection"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Season *
              </label>
              <select
                value={cropForm.season}
                onChange={(e) => setCropForm((p) => ({ ...p, season: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {["Kharif", "Rabi", "Summer", "Perennial"].map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Cultivated Area (Acres) *
              </label>
              <input
                type="number"
                step="0.01"
                min="0.01"
                max={Number(farm.area_acres)}
                value={cropForm.planted_area_acres}
                onChange={(e) =>
                  setCropForm((p) => ({ ...p, planted_area_acres: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Sowing / Planting Date *
              </label>
              <input
                type="date"
                value={cropForm.sowing_date}
                onChange={(e) =>
                  setCropForm((p) => ({ ...p, sowing_date: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Expected Harvest Date
              </label>
              <input
                type="date"
                value={cropForm.expected_harvest_date}
                onChange={(e) =>
                  setCropForm((p) => ({
                    ...p,
                    expected_harvest_date: e.target.value,
                  }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Initial Growth Stage *
              </label>
              <input
                type="text"
                value={cropForm.growth_stage}
                onChange={(e) =>
                  setCropForm((p) => ({ ...p, growth_stage: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div className="sm:col-span-2 lg:col-span-3 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowAddCrop(false)}
                className="rounded-xl border border-border-subtle px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingCrop}
                className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-60"
              >
                {savingCrop && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                <span>Save Crop</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Crops on this Farm (Active + History) */}
      <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
        <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
          <div className="flex items-center gap-2">
            <Sprout className="h-4 w-4 text-agri-700" />
            <h3 className="font-display text-base font-bold text-forest-950">
              Crops &amp; Cultivation History ({crops.length})
            </h3>
          </div>
        </div>

        {crops.length === 0 ? (
          <p className="text-sm text-slate-500">
            No crops recorded on this parcel yet. Click &ldquo;Add Crop&rdquo; above.
          </p>
        ) : (
          <div className="space-y-4">
            {crops.map((crop) => (
              <div
                key={crop.id}
                className="rounded-xl border border-border-subtle bg-surface-canvas p-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <h4 className="font-display text-base font-bold text-forest-950">
                        {crop.crop_name}
                      </h4>
                      {crop.variety && (
                        <StatusBadge
                          label={
                            crop.support_advisory?.variety_verified
                              ? `${crop.variety} (Verified)`
                              : `${crop.variety} (Custom)`
                          }
                          tone={
                            crop.support_advisory?.variety_verified
                              ? "success"
                              : "warning"
                          }
                        />
                      )}
                      <StatusBadge label={crop.season} tone="neutral" />
                    </div>
                    <p className="mt-1 text-xs text-slate-600">
                      Area: {Number(crop.planted_area_acres)} ac &bull; Stage:{" "}
                      {crop.growth_stage} &bull; Sown: {crop.sowing_date}
                      {crop.expected_harvest_date
                        ? ` • Exp. Harvest: ${crop.expected_harvest_date}`
                        : ""}
                    </p>
                  </div>

                  <select
                    aria-label={`Status for ${crop.crop_name}`}
                    value={crop.status}
                    onChange={(e) => handleStatusChange(crop, e.target.value)}
                    className="rounded-lg border border-border-subtle bg-white px-2.5 py-1.5 text-xs font-semibold text-forest-950"
                  >
                    <option value="planned">Planned</option>
                    <option value="active">Active</option>
                    <option value="harvested">Harvested</option>
                    <option value="failed">Failed</option>
                  </select>
                </div>

                {crop.support_advisory?.limitation_notice && (
                  <p className="mt-2.5 flex items-start gap-1.5 text-[11px] text-slate-600">
                    <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                    <span>{crop.support_advisory.limitation_notice}</span>
                  </p>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
