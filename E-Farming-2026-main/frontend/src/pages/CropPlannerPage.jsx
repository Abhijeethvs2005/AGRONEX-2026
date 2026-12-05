import {
  AlertCircle,
  BellRing,
  Calendar as CalendarIcon,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  Info,
  ListChecks,
  Loader2,
  Plus,
  Sprout,
  Trash2,
  X,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { SpeakButton } from "../components/SpeakButton";
import { StatusBadge } from "../components/StatusBadge";
import { useLanguage } from "../context/LanguageContext";
import {
  createCrop,
  createCropActivity,
  deleteCrop,
  deleteCropActivity,
  fetchCropCatalog,
  listCropActivities,
  listCrops,
  updateCrop,
  updateCropActivity,
} from "../services/cropService";
import { listFarms } from "../services/farmService";

const ACTIVITY_TYPES = [
  { value: "sowing", label: "Sowing / Planting" },
  { value: "irrigation", label: "Irrigation" },
  { value: "fertilizer", label: "Nutrient / Fertilizer Application" },
  { value: "weeding", label: "Weeding / Inter-cultivation" },
  { value: "pest_control", label: "Pest & Disease Management" },
  { value: "inspection", label: "Field Inspection" },
  { value: "harvest", label: "Harvesting" },
  { value: "other", label: "Other" },
];

const SEASONS = ["Kharif", "Rabi", "Summer", "Perennial"];

function toIsoDate(d) {
  return d.toISOString().slice(0, 10);
}

function addDays(isoDateStr, days) {
  const d = new Date(`${isoDateStr}T00:00:00`);
  d.setDate(d.getDate() + days);
  return toIsoDate(d);
}

export function CropPlannerPage() {
  const { language } = useLanguage();
  const todayStr = useMemo(() => toIsoDate(new Date()), []);
  const weekEndStr = useMemo(() => addDays(todayStr, 7), [todayStr]);
  const reminderCutoffStr = useMemo(() => addDays(todayStr, 3), [todayStr]);

  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);
  const [activities, setActivities] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [catalogNotice, setCatalogNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Filters & Tabs
  const [cropTab, setCropTab] = useState("active"); // "active" | "history" | "all"
  const [taskTab, setTaskTab] = useState("daily"); // "daily" | "weekly" | "completed" | "all"
  const [calendarMonth, setCalendarMonth] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });
  const [selectedDay, setSelectedDay] = useState(todayStr);

  // Forms
  const [showCropForm, setShowCropForm] = useState(false);
  const [showActivityForm, setShowActivityForm] = useState(false);
  const [savingCrop, setSavingCrop] = useState(false);
  const [savingActivity, setSavingActivity] = useState(false);
  const [formError, setFormError] = useState("");

  const [cropForm, setCropForm] = useState({
    farm_id: "",
    crop_name: "Arecanut",
    custom_crop_name: "",
    variety: "",
    custom_variety: "",
    season: "Perennial",
    sowing_date: todayStr,
    expected_harvest_date: "",
    planted_area_acres: "1.0",
    growth_stage: "Nursery (0–1 Year)",
    status: "active",
    notes: "",
  });

  const [activityForm, setActivityForm] = useState({
    crop_id: "",
    activity_type: "inspection",
    title: "",
    description: "",
    scheduled_date: todayStr,
  });

  const loadPlannerData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, cropsRes, actsRes, catalogRes] = await Promise.all([
        listFarms(),
        listCrops({ language }),
        listCropActivities(),
        fetchCropCatalog({ language }),
      ]);
      const farmList = farmsRes.items || [];
      const cropList = cropsRes.items || [];
      setFarms(farmList);
      setCrops(cropList);
      setActivities(actsRes.items || []);
      setCatalog(catalogRes.items || []);
      setCatalogNotice(catalogRes.limitation_notice || "");

      setCropForm((prev) => ({
        ...prev,
        farm_id: prev.farm_id || farmList[0]?.id || "",
      }));
      setActivityForm((prev) => ({
        ...prev,
        crop_id: prev.crop_id || cropList[0]?.id || "",
      }));
    } catch (err) {
      setError(err?.message || "Failed to load crop planner data.");
    } finally {
      setLoading(false);
    }
  }, [language]);

  useEffect(() => {
    loadPlannerData();
  }, [loadPlannerData]);

  const selectedCatalogEntry = catalog.find(
    (item) => item.crop_name === cropForm.crop_name,
  );

  const visibleCrops = useMemo(() => {
    if (cropTab === "active") {
      return crops.filter((c) => c.status === "active" || c.status === "planned");
    }
    if (cropTab === "history") {
      return crops.filter((c) => c.status === "harvested" || c.status === "failed");
    }
    return crops;
  }, [crops, cropTab]);

  const dailyTasks = useMemo(
    () => activities.filter((a) => a.scheduled_date === selectedDay && a.status !== "completed"),
    [activities, selectedDay],
  );
  const weeklyTasks = useMemo(
    () =>
      activities.filter(
        (a) =>
          a.scheduled_date >= todayStr &&
          a.scheduled_date <= weekEndStr &&
          a.status !== "completed",
      ),
    [activities, todayStr, weekEndStr],
  );
  const completedTasks = useMemo(
    () => activities.filter((a) => a.status === "completed"),
    [activities],
  );
  const upcomingReminders = useMemo(
    () =>
      activities.filter(
        (a) =>
          a.status !== "completed" &&
          a.status !== "skipped" &&
          a.scheduled_date <= reminderCutoffStr,
      ),
    [activities, reminderCutoffStr],
  );

  const displayedTasks =
    taskTab === "daily"
      ? dailyTasks
      : taskTab === "weekly"
        ? weeklyTasks
        : taskTab === "completed"
          ? completedTasks
          : activities;

  const calendarDays = useMemo(() => {
    const year = calendarMonth.getFullYear();
    const month = calendarMonth.getMonth();
    const firstWeekday = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();

    const cells = [];
    for (let i = 0; i < firstWeekday; i += 1) {
      cells.push(null);
    }
    for (let day = 1; day <= daysInMonth; day += 1) {
      const iso = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
      const count = activities.filter((a) => a.scheduled_date === iso).length;
      cells.push({ day, iso, count });
    }
    return cells;
  }, [calendarMonth, activities]);

  const handleCreateCrop = async (e) => {
    e.preventDefault();
    setFormError("");

    const resolvedName =
      cropForm.crop_name === "__custom__"
        ? cropForm.custom_crop_name.trim()
        : cropForm.crop_name;
    const resolvedVariety =
      cropForm.variety === "__custom__"
        ? cropForm.custom_variety.trim()
        : cropForm.variety.trim();

    if (!cropForm.farm_id) {
      setFormError("Select a farm before adding a crop.");
      return;
    }
    if (resolvedName.length < 2) {
      setFormError("Enter a valid crop name.");
      return;
    }
    const areaNum = Number(cropForm.planted_area_acres);
    if (!cropForm.planted_area_acres || Number.isNaN(areaNum) || areaNum <= 0) {
      setFormError("Cultivated area must be greater than 0.");
      return;
    }

    setSavingCrop(true);
    try {
      await createCrop({
        farm_id: cropForm.farm_id,
        crop_name: resolvedName,
        variety: resolvedVariety || null,
        season: cropForm.season,
        sowing_date: cropForm.sowing_date,
        expected_harvest_date: cropForm.expected_harvest_date || null,
        planted_area_acres: areaNum,
        growth_stage: cropForm.growth_stage.trim() || "Sowing",
        status: cropForm.status,
        notes: cropForm.notes.trim() || null,
      });
      setShowCropForm(false);
      await loadPlannerData();
    } catch (err) {
      setFormError(err?.message || "Unable to add crop.");
    } finally {
      setSavingCrop(false);
    }
  };

  const handleCreateActivity = async (e) => {
    e.preventDefault();
    setFormError("");

    if (!activityForm.crop_id) {
      setFormError("Select a crop for this farming activity.");
      return;
    }
    if (activityForm.title.trim().length < 2) {
      setFormError("Enter an activity title (min 2 characters).");
      return;
    }

    setSavingActivity(true);
    try {
      await createCropActivity({
        crop_id: activityForm.crop_id,
        activity_type: activityForm.activity_type,
        title: activityForm.title.trim(),
        description: activityForm.description.trim() || null,
        scheduled_date: activityForm.scheduled_date,
        status: "scheduled",
      });
      setActivityForm((prev) => ({ ...prev, title: "", description: "" }));
      setShowActivityForm(false);
      await loadPlannerData();
    } catch (err) {
      setFormError(err?.message || "Unable to schedule activity.");
    } finally {
      setSavingActivity(false);
    }
  };

  const handleToggleActivityComplete = async (activity) => {
    const nextStatus = activity.status === "completed" ? "scheduled" : "completed";
    try {
      await updateCropActivity(activity.id, {
        activity_type: activity.activity_type,
        title: activity.title,
        description: activity.description,
        scheduled_date: activity.scheduled_date,
        status: nextStatus,
      });
      await loadPlannerData();
    } catch (err) {
      setError(err?.message || "Failed to update activity.");
    }
  };

  const handleAdvanceCropStage = async (crop, nextStage, nextStatus = crop.status) => {
    try {
      await updateCrop(crop.id, {
        crop_name: crop.crop_name,
        variety: crop.variety,
        season: crop.season,
        sowing_date: crop.sowing_date,
        expected_harvest_date: crop.expected_harvest_date,
        actual_harvest_date:
          nextStatus === "harvested" ? todayStr : crop.actual_harvest_date,
        planted_area_acres: Number(crop.planted_area_acres),
        growth_stage: nextStage,
        status: nextStatus,
        expected_yield_quintals: crop.expected_yield_quintals,
        notes: crop.notes,
      });
      await loadPlannerData();
    } catch (err) {
      setError(err?.message || "Failed to update crop stage.");
    }
  };

  const handleDeleteCrop = async (crop) => {
    if (!window.confirm(`Remove "${crop.crop_name}" and its scheduled activities?`)) {
      return;
    }
    try {
      await deleteCrop(crop.id);
      await loadPlannerData();
    } catch (err) {
      setError(err?.message || "Failed to delete crop.");
    }
  };

  const handleDeleteActivity = async (activityId) => {
    try {
      await deleteCropActivity(activityId);
      await loadPlannerData();
    } catch (err) {
      setError(err?.message || "Failed to delete activity.");
    }
  };

  if (loading) {
    return (
      <div className="space-y-4 animate-pulse">
        <div className="h-20 rounded-2xl bg-surface-muted" />
        <div className="h-64 rounded-2xl bg-surface-muted" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Action & Limitation Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div>
          <h2 className="font-display text-lg font-bold text-forest-950">
            Crop Lifecycle &amp; Activity Planner
          </h2>
          <p className="text-xs text-slate-500">
            ICAR / CPCRI / UAS Karnataka priority crops: Arecanut, Coconut,
            Paddy, Banana, Cashew &amp; Black pepper.
          </p>
        </div>

        <div className="flex flex-wrap gap-2.5">
          <button
            type="button"
            disabled={farms.length === 0}
            onClick={() => {
              setFormError("");
              setShowActivityForm(false);
              setShowCropForm((prev) => !prev);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-50"
          >
            <Plus className="h-4 w-4" />
            <span>Add Crop</span>
          </button>
          <button
            type="button"
            disabled={crops.length === 0}
            onClick={() => {
              setFormError("");
              setShowCropForm(false);
              setShowActivityForm((prev) => !prev);
            }}
            className="inline-flex items-center gap-1.5 rounded-xl border border-agri-200 bg-agri-50 px-4 py-2 text-xs font-semibold text-forest-900 hover:bg-agri-100 disabled:opacity-50"
          >
            <CalendarIcon className="h-4 w-4 text-agri-700" />
            <span>Schedule Activity</span>
          </button>
        </div>
      </div>

      {catalogNotice && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-xs text-amber-950">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <span>{catalogNotice}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {farms.length === 0 && (
        <div className="rounded-2xl border border-border-subtle bg-white p-8 text-center shadow-[var(--shadow-card)]">
          <Sprout className="mx-auto h-10 w-10 text-agri-600" />
          <p className="mt-2 font-display text-base font-bold text-forest-950">
            Create a farm before adding crops
          </p>
          <Link
            to="/farms"
            className="mt-4 inline-flex items-center rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white"
          >
            Go to My Farms
          </Link>
        </div>
      )}

      {/* Add Crop Form */}
      {showCropForm && (
        <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
          <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
            <h3 className="font-display text-base font-bold text-forest-950">
              Add New Crop Cycle
            </h3>
            <button
              type="button"
              onClick={() => setShowCropForm(false)}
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

          <form onSubmit={handleCreateCrop} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Farm Parcel *
              </label>
              <select
                value={cropForm.farm_id}
                onChange={(e) => setCropForm((p) => ({ ...p, farm_id: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name} ({Number(f.area_acres).toFixed(2)} ac)
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Crop *
              </label>
              <select
                value={cropForm.crop_name}
                onChange={(e) => {
                  const val = e.target.value;
                  const entry = catalog.find((c) => c.crop_name === val);
                  setCropForm((p) => ({
                    ...p,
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
                  placeholder="Enter crop name"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Variety (ICAR / UAS Verified)
              </label>
              {selectedCatalogEntry ? (
                <select
                  value={cropForm.variety}
                  onChange={(e) => setCropForm((p) => ({ ...p, variety: e.target.value }))}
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
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
                />
              )}
            </div>

            {cropForm.variety === "__custom__" && selectedCatalogEntry && (
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Custom Variety
                </label>
                <input
                  type="text"
                  value={cropForm.custom_variety}
                  onChange={(e) =>
                    setCropForm((p) => ({ ...p, custom_variety: e.target.value }))
                  }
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
                {SEASONS.map((s) => (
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
                value={cropForm.planted_area_acres}
                onChange={(e) =>
                  setCropForm((p) => ({ ...p, planted_area_acres: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Sowing Date *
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
                  setCropForm((p) => ({ ...p, expected_harvest_date: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Current Lifecycle Stage *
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
                onClick={() => setShowCropForm(false)}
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

      {/* Schedule Activity Form */}
      {showActivityForm && (
        <section className="rounded-2xl border border-agri-200 bg-white p-6 shadow-[var(--shadow-card)]">
          <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
            <h3 className="font-display text-base font-bold text-forest-950">
              Schedule Farming Activity
            </h3>
            <button
              type="button"
              onClick={() => setShowActivityForm(false)}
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

          <form onSubmit={handleCreateActivity} className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Crop *
              </label>
              <select
                value={activityForm.crop_id}
                onChange={(e) =>
                  setActivityForm((p) => ({ ...p, crop_id: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {crops.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.crop_name} ({c.farm_name || "Farm"})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Activity Type *
              </label>
              <select
                value={activityForm.activity_type}
                onChange={(e) =>
                  setActivityForm((p) => ({ ...p, activity_type: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {ACTIVITY_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Task Title *
              </label>
              <input
                type="text"
                value={activityForm.title}
                onChange={(e) =>
                  setActivityForm((p) => ({ ...p, title: e.target.value }))
                }
                placeholder="e.g., Basin cleaning & mulching"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Scheduled Date *
              </label>
              <input
                type="date"
                value={activityForm.scheduled_date}
                onChange={(e) =>
                  setActivityForm((p) => ({ ...p, scheduled_date: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-xs font-semibold text-slate-700">
                Notes (Optional)
              </label>
              <input
                type="text"
                value={activityForm.description}
                onChange={(e) =>
                  setActivityForm((p) => ({ ...p, description: e.target.value }))
                }
                placeholder="Observations or RSK/KVK reference"
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div className="sm:col-span-2 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowActivityForm(false)}
                className="rounded-xl border border-border-subtle px-4 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={savingActivity}
                className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-60"
              >
                {savingActivity && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                <span>Save Activity</span>
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Crop Lifecycle Timeline & History */}
      <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle pb-3">
          <div className="flex items-center gap-2">
            <Sprout className="h-4 w-4 text-agri-700" />
            <h3 className="font-display text-base font-bold text-forest-950">
              Crop Lifecycle Timeline &amp; History
            </h3>
          </div>

          <div className="flex gap-1.5">
            {[
              { id: "active", label: "Active" },
              { id: "history", label: "History" },
              { id: "all", label: "All" },
            ].map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => setCropTab(tab.id)}
                className={`rounded-lg px-3 py-1 text-xs font-semibold transition ${
                  cropTab === tab.id
                    ? "bg-forest-900 text-white"
                    : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {visibleCrops.length === 0 ? (
          <p className="text-sm text-slate-500">
            No crops found in this view. Add a crop above to start tracking its
            lifecycle.
          </p>
        ) : (
          <div className="space-y-4">
            {visibleCrops.map((crop) => {
              const stages = crop.support_advisory?.lifecycle_stages || [];
              const currentIdx = stages.findIndex(
                (s) => s.toLowerCase() === crop.growth_stage.toLowerCase(),
              );

              return (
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
                                ? `${crop.variety} • Verified`
                                : `${crop.variety} • Custom`
                            }
                            tone={
                              crop.support_advisory?.variety_verified
                                ? "success"
                                : "warning"
                            }
                          />
                        )}
                        <StatusBadge label={crop.season} tone="neutral" />
                        <StatusBadge
                          label={crop.status}
                          tone={crop.status === "active" ? "success" : "neutral"}
                        />
                      </div>
                      <p className="mt-1 text-xs text-slate-600">
                        {crop.farm_name || "Farm"} &bull; {Number(crop.planted_area_acres)} ac &bull; Sown:{" "}
                        {crop.sowing_date}
                        {crop.expected_harvest_date
                          ? ` • Exp. Harvest: ${crop.expected_harvest_date}`
                          : ""}
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <select
                        aria-label={`Update status for ${crop.crop_name}`}
                        value={crop.status}
                        onChange={(e) =>
                          handleAdvanceCropStage(crop, crop.growth_stage, e.target.value)
                        }
                        className="rounded-lg border border-border-subtle bg-white px-2.5 py-1 text-xs font-semibold text-forest-950"
                      >
                        <option value="planned">Planned</option>
                        <option value="active">Active</option>
                        <option value="harvested">Harvested</option>
                        <option value="failed">Failed</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => handleDeleteCrop(crop)}
                        title="Delete crop"
                        className="rounded-lg border border-rose-200 bg-white p-1.5 text-rose-600 hover:bg-rose-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>

                  {/* Lifecycle Stages Timeline */}
                  {stages.length > 0 ? (
                    <div className="mt-4">
                      <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                        Verified Lifecycle Stages ({crop.support_advisory.source_authority})
                      </p>
                      <div className="grid gap-2 sm:grid-cols-4 lg:grid-cols-6">
                        {stages.map((stage, idx) => {
                          const isCurrent =
                            idx === currentIdx ||
                            (currentIdx === -1 && idx === 0 && crop.status === "active");
                          const isPast = currentIdx > -1 && idx < currentIdx;
                          return (
                            <button
                              key={stage}
                              type="button"
                              onClick={() => handleAdvanceCropStage(crop, stage)}
                              className={`rounded-xl border px-3 py-2 text-left text-xs transition ${
                                isCurrent
                                  ? "border-agri-600 bg-agri-50 font-semibold text-forest-950 ring-1 ring-agri-600"
                                  : isPast
                                    ? "border-emerald-200 bg-white text-emerald-800"
                                    : "border-border-subtle bg-white text-slate-600 hover:bg-surface-muted"
                              }`}
                            >
                              <span className="block text-[10px] font-bold uppercase text-slate-400">
                                Stage {idx + 1}
                              </span>
                              <span className="mt-0.5 block leading-snug">{stage}</span>
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ) : (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                      <p className="text-xs text-amber-800">
                        Current stage: <strong>{crop.growth_stage}</strong>.{" "}
                        {crop.support_advisory?.limitation_notice}
                      </p>
                      {crop.support_advisory?.limitation_notice && (
                        <SpeakButton
                          compact
                          language={language}
                          text={crop.support_advisory.limitation_notice}
                        />
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Calendar + Daily / Weekly / Completed Tasks + Upcoming Reminders */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Monthly Calendar */}
        <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] lg:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="font-display text-base font-bold text-forest-950">
              Farming Activity Calendar
            </h3>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                aria-label="Previous month"
                onClick={() =>
                  setCalendarMonth(
                    (m) => new Date(m.getFullYear(), m.getMonth() - 1, 1),
                  )
                }
                className="rounded-lg border border-border-subtle p-1.5 text-slate-600 hover:bg-surface-muted"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span className="min-w-[110px] text-center text-xs font-semibold text-forest-950">
                {calendarMonth.toLocaleString("en-IN", {
                  month: "long",
                  year: "numeric",
                })}
              </span>
              <button
                type="button"
                aria-label="Next month"
                onClick={() =>
                  setCalendarMonth(
                    (m) => new Date(m.getFullYear(), m.getMonth() + 1, 1),
                  )
                }
                className="rounded-lg border border-border-subtle p-1.5 text-slate-600 hover:bg-surface-muted"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-7 gap-1 text-center text-[11px] font-semibold text-slate-400">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
              <div key={d} className="py-1">
                {d}
              </div>
            ))}
          </div>

          <div className="mt-1 grid grid-cols-7 gap-1">
            {calendarDays.map((cell, index) =>
              cell === null ? (
                <div key={`blank-${index}`} className="h-10" />
              ) : (
                <button
                  key={cell.iso}
                  type="button"
                  onClick={() => {
                    setSelectedDay(cell.iso);
                    setTaskTab("daily");
                    setActivityForm((prev) => ({
                      ...prev,
                      scheduled_date: cell.iso,
                    }));
                  }}
                  className={`relative flex h-10 flex-col items-center justify-center rounded-xl text-xs transition ${
                    selectedDay === cell.iso
                      ? "bg-forest-900 font-bold text-white"
                      : cell.iso === todayStr
                        ? "border border-agri-500 bg-agri-50 font-semibold text-forest-950"
                        : "hover:bg-surface-muted text-slate-700"
                  }`}
                >
                  <span>{cell.day}</span>
                  {cell.count > 0 && (
                    <span
                      className={`mt-0.5 h-1.5 w-1.5 rounded-full ${
                        selectedDay === cell.iso ? "bg-agri-400" : "bg-agri-600"
                      }`}
                    />
                  )}
                </button>
              ),
            )}
          </div>
        </section>

        {/* Task Lists & Reminders */}
        <div className="space-y-6 lg:col-span-7">
          {/* Upcoming Reminders */}
          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <BellRing className="h-4 w-4 text-amber-600" />
                <h3 className="font-display text-sm font-bold text-forest-950">
                  Upcoming Activity Reminders (Due within 3 days)
                </h3>
              </div>
              <StatusBadge
                label={`${upcomingReminders.length} due`}
                tone={upcomingReminders.length > 0 ? "warning" : "neutral"}
              />
            </div>

            {upcomingReminders.length === 0 ? (
              <p className="text-xs text-slate-500">
                No urgent tasks due in the next 3 days.
              </p>
            ) : (
              <div className="space-y-2">
                {upcomingReminders.map((rem) => (
                  <div
                    key={rem.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50/70 px-3.5 py-2.5 text-xs"
                  >
                    <div>
                      <p className="font-semibold text-forest-950">{rem.title}</p>
                      <p className="text-slate-600">
                        {rem.crop_name} &bull; Scheduled: {rem.scheduled_date}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleToggleActivityComplete(rem)}
                      className="rounded-lg bg-forest-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-forest-800"
                    >
                      Mark Done
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Daily / Weekly / Completed Tabs */}
          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle pb-3">
              <div className="flex items-center gap-2">
                <ListChecks className="h-4 w-4 text-agri-700" />
                <h3 className="font-display text-base font-bold text-forest-950">
                  Farming Tasks
                </h3>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {[
                  { id: "daily", label: `Daily (${selectedDay})` },
                  { id: "weekly", label: `Weekly (${weeklyTasks.length})` },
                  { id: "completed", label: `Completed (${completedTasks.length})` },
                  { id: "all", label: `All (${activities.length})` },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setTaskTab(tab.id)}
                    className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                      taskTab === tab.id
                        ? "bg-forest-900 text-white"
                        : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>
            </div>

            {displayedTasks.length === 0 ? (
              <p className="text-sm text-slate-500">
                No tasks in this view. Select a date or click &ldquo;Schedule
                Activity&rdquo; to add one.
              </p>
            ) : (
              <ul className="space-y-2.5">
                {displayedTasks.map((task) => (
                  <li
                    key={task.id}
                    className="flex items-start justify-between gap-3 rounded-xl border border-border-subtle bg-surface-canvas p-3.5"
                  >
                    <div className="flex items-start gap-3">
                      <button
                        type="button"
                        onClick={() => handleToggleActivityComplete(task)}
                        title={
                          task.status === "completed"
                            ? "Mark as scheduled"
                            : "Mark as completed"
                        }
                        className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition ${
                          task.status === "completed"
                            ? "border-agri-600 bg-agri-600 text-white"
                            : "border-slate-300 bg-white text-transparent hover:border-agri-600"
                        }`}
                      >
                        <CheckCircle2 className="h-3.5 w-3.5" />
                      </button>
                      <div>
                        <p
                          className={`text-sm font-semibold ${
                            task.status === "completed"
                              ? "line-through text-slate-400"
                              : "text-forest-950"
                          }`}
                        >
                          {task.title}
                        </p>
                        <p className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                          <span>{task.crop_name}</span>
                          <span>&bull;</span>
                          <span className="inline-flex items-center gap-1">
                            <Clock className="h-3 w-3" />
                            {task.scheduled_date}
                          </span>
                          <StatusBadge label={task.activity_type} tone="neutral" />
                        </p>
                        {task.description && (
                          <p className="mt-1 text-xs text-slate-600">
                            {task.description}
                          </p>
                        )}
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => handleDeleteActivity(task.id)}
                      title="Delete task"
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
