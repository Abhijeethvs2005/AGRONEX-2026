import { AlertCircle, CheckCircle2, LandPlot, Loader2, LogOut, Save } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import {
  FARMER_CATEGORIES,
  KARNATAKA_DISTRICTS,
  LANGUAGE_OPTIONS,
} from "../config/karnatakaOptions";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";
import { fetchMyFarms } from "../services/profileService";

export function ProfileSettingsPage() {
  const navigate = useNavigate();
  const { user, profile, saveProfile, logout } = useAuth();
  const { setLanguage, t } = useLanguage();

  const [form, setForm] = useState({
    full_name: "",
    phone: "",
    preferred_language: "en",
    state: "Karnataka",
    district: "Mandya",
    taluk: "",
    village: "",
    farming_experience_years: "0",
    farmer_category: "",
  });
  const [farms, setFarms] = useState([]);
  const [farmsLoading, setFarmsLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (profile) {
      setForm({
        full_name: profile.full_name || "",
        phone: profile.phone || "",
        preferred_language: profile.preferred_language || "en",
        state: profile.state || "Karnataka",
        district: profile.district || "Mandya",
        taluk: profile.taluk || "",
        village: profile.village || "",
        farming_experience_years: String(profile.farming_experience_years ?? 0),
        farmer_category: profile.farmer_category || "",
      });
    }
  }, [profile]);

  useEffect(() => {
    setFarmsLoading(true);
    fetchMyFarms()
      .then((res) => setFarms(res.items || []))
      .catch(() => setFarms([]))
      .finally(() => setFarmsLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setError("");
    setSaveMessage("");

    if (form.full_name.trim().length < 2 || form.village.trim().length < 2) {
      setError("Full name and village must each contain at least 2 characters.");
      return;
    }

    setSaving(true);
    try {
      await saveProfile({
        full_name: form.full_name.trim(),
        phone: form.phone.trim() || null,
        preferred_language: form.preferred_language,
        state: form.state.trim(),
        district: form.district.trim(),
        taluk: form.taluk.trim() || null,
        village: form.village.trim(),
        farming_experience_years: Number(form.farming_experience_years || 0),
        farmer_category: form.farmer_category || null,
      });
      setLanguage(form.preferred_language, { persistToProfile: false });
      setSaveMessage(t("settings.profileSaved"));
    } catch (err) {
      setError(err?.message || "Unable to update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-12">
        <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] lg:col-span-7">
          <div className="mb-4 flex items-center justify-between border-b border-border-subtle pb-3">
            <div>
              <h2 className="font-display text-base font-bold text-forest-950">
                {t("settings.profileTitle")}
              </h2>
              <p className="text-xs text-slate-500">
                Linked to authenticated ID: {user?.user_id}
              </p>
            </div>
            <StatusBadge
              label={profile?.onboarding_completed ? "Onboarded" : "Incomplete"}
              tone={profile?.onboarding_completed ? "success" : "warning"}
            />
          </div>

          {error && (
            <div className="mb-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
              <span>{error}</span>
            </div>
          )}

          {saveMessage && (
            <div className="mb-4 flex items-start gap-2 rounded-xl border border-agri-200 bg-agri-50 px-3.5 py-2.5 text-xs text-forest-900">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-agri-700" />
              <span>{saveMessage}</span>
            </div>
          )}

          <form onSubmit={handleSave} className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Full Name
              </label>
              <input
                type="text"
                value={form.full_name}
                onChange={(e) => setForm((p) => ({ ...p, full_name: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Email
              </label>
              <input
                type="email"
                disabled
                value={user?.email || profile?.email || ""}
                className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-sm text-slate-500"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Phone
              </label>
              <input
                type="tel"
                value={form.phone}
                onChange={(e) => setForm((p) => ({ ...p, phone: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                {t("settings.preferredLanguage")}
              </label>
              <select
                value={form.preferred_language}
                onChange={(e) => {
                  const nextLang = e.target.value;
                  setForm((p) => ({ ...p, preferred_language: nextLang }));
                  setLanguage(nextLang, { persistToProfile: false });
                }}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {LANGUAGE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                District
              </label>
              <select
                value={form.district}
                onChange={(e) => setForm((p) => ({ ...p, district: e.target.value }))}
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
                Village
              </label>
              <input
                type="text"
                value={form.village}
                onChange={(e) => setForm((p) => ({ ...p, village: e.target.value }))}
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Experience (Years)
              </label>
              <input
                type="number"
                min="0"
                max="90"
                value={form.farming_experience_years}
                onChange={(e) =>
                  setForm((p) => ({
                    ...p,
                    farming_experience_years: e.target.value,
                  }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Farmer Category
              </label>
              <select
                value={form.farmer_category}
                onChange={(e) =>
                  setForm((p) => ({ ...p, farmer_category: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600"
              >
                {FARMER_CATEGORIES.map((cat) => (
                  <option key={cat.value} value={cat.value}>
                    {cat.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="sm:col-span-2 flex flex-wrap items-center justify-between gap-3 pt-2">
              <button
                type="submit"
                disabled={saving}
                className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-forest-800 disabled:opacity-60"
              >
                {saving ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Save className="h-4 w-4" />
                )}
                <span>{t("common.save")}</span>
              </button>

              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2 text-sm font-semibold text-rose-700 transition hover:bg-rose-100"
              >
                <LogOut className="h-4 w-4" />
                <span>{t("common.signOut")}</span>
              </button>
            </div>
          </form>
        </section>

        <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] lg:col-span-5">
          <div className="mb-4 flex items-center gap-2 border-b border-border-subtle pb-3">
            <LandPlot className="h-4 w-4 text-agri-700" />
            <h2 className="font-display text-base font-bold text-forest-950">
              Registered Farms
            </h2>
          </div>

          {farmsLoading ? (
            <p className="text-xs text-slate-500">Loading your farms...</p>
          ) : farms.length === 0 ? (
            <p className="text-xs text-slate-500">No farms registered yet.</p>
          ) : (
            <div className="space-y-3">
              {farms.map((farm) => (
                <div
                  key={farm.id}
                  className="rounded-xl border border-border-subtle bg-surface-canvas p-3.5"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-sm font-semibold text-forest-950">
                      {farm.name}
                    </p>
                    <StatusBadge
                      label={`${farm.land_area} ${farm.area_unit}`}
                      tone="success"
                    />
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    {farm.location || `${farm.district}, ${farm.taluk}`}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Irrigation: {farm.irrigation_type}
                    {farm.soil_type ? ` • Soil: ${farm.soil_type}` : ""}
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
