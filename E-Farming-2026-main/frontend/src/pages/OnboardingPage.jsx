import { AlertCircle, CheckCircle2, LandPlot, Loader2, LogOut, User } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AREA_UNITS,
  FARMER_CATEGORIES,
  IRRIGATION_TYPES,
  KARNATAKA_DISTRICTS,
  LANGUAGE_OPTIONS,
  SOIL_TYPES,
} from "../config/karnatakaOptions";
import { useAuth } from "../context/AuthContext";
import { useLanguage } from "../context/LanguageContext";

export function OnboardingPage() {
  const navigate = useNavigate();
  const { user, profile, completeOnboarding, logout } = useAuth();
  const { language, setLanguage, t } = useLanguage();

  const [profileForm, setProfileForm] = useState({
    full_name: "",
    phone: "",
    state: "Karnataka",
    district: "Mandya",
    taluk: "",
    village: "",
    preferred_language: language || "en",
    farming_experience_years: "",
    farmer_category: "",
  });

  const [farmForm, setFarmForm] = useState({
    name: "",
    land_area: "",
    area_unit: "acres",
    location: "",
    soil_type: "",
    irrigation_type: "rainfed",
    latitude: "",
    longitude: "",
  });

  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (profile) {
      setProfileForm((prev) => ({
        ...prev,
        full_name: profile.full_name || prev.full_name,
        phone: profile.phone || "",
        state: profile.state || "Karnataka",
        district: profile.district || "Mandya",
        taluk: profile.taluk || "",
        village: profile.village || "",
        preferred_language: profile.preferred_language || "en",
        farming_experience_years:
          profile.farming_experience_years !== null &&
          profile.farming_experience_years !== undefined
            ? String(profile.farming_experience_years)
            : "",
        farmer_category: profile.farmer_category || "",
      }));
    }
  }, [profile]);

  const validate = () => {
    const nextErrors = {};
    if (profileForm.full_name.trim().length < 2) {
      nextErrors.full_name = "Full name is required (min 2 characters)";
    }
    if (!profileForm.state.trim()) {
      nextErrors.state = "State is required";
    }
    if (!profileForm.district.trim()) {
      nextErrors.district = "District is required";
    }
    if (profileForm.village.trim().length < 2) {
      nextErrors.village = "Village name is required";
    }
    const exp = Number(profileForm.farming_experience_years);
    if (
      profileForm.farming_experience_years === "" ||
      Number.isNaN(exp) ||
      exp < 0 ||
      exp > 90
    ) {
      nextErrors.farming_experience_years = "Enter valid farming years (0–90)";
    }

    if (farmForm.name.trim().length < 2) {
      nextErrors.farm_name = "Farm name is required";
    }
    const area = Number(farmForm.land_area);
    if (!farmForm.land_area || Number.isNaN(area) || area <= 0) {
      nextErrors.land_area = "Enter a valid land area greater than 0";
    }
    if (farmForm.location.trim().length < 2) {
      nextErrors.location = "Farm location is required";
    }

    const hasLat = farmForm.latitude.trim() !== "";
    const hasLng = farmForm.longitude.trim() !== "";
    if (hasLat !== hasLng) {
      nextErrors.coordinates = "Provide both latitude and longitude, or leave both blank";
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setServerError("");
    if (!validate()) return;

    setSubmitting(true);
    try {
      await completeOnboarding({
        profile: {
          full_name: profileForm.full_name.trim(),
          phone: profileForm.phone.trim() || null,
          preferred_language: profileForm.preferred_language,
          state: profileForm.state.trim(),
          district: profileForm.district.trim(),
          taluk: profileForm.taluk.trim() || null,
          village: profileForm.village.trim(),
          farming_experience_years: Number(profileForm.farming_experience_years),
          farmer_category: profileForm.farmer_category || null,
        },
        farm: {
          name: farmForm.name.trim(),
          land_area: Number(farmForm.land_area),
          area_unit: farmForm.area_unit,
          location: farmForm.location.trim(),
          district: profileForm.district.trim(),
          taluk: profileForm.taluk.trim() || profileForm.district.trim(),
          village: profileForm.village.trim(),
          soil_type: farmForm.soil_type || null,
          irrigation_type: farmForm.irrigation_type,
          latitude: farmForm.latitude.trim() ? Number(farmForm.latitude) : null,
          longitude: farmForm.longitude.trim() ? Number(farmForm.longitude) : null,
        },
      });
      navigate("/dashboard", { replace: true });
    } catch (err) {
      setServerError(err?.message || "Failed to save onboarding details.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="min-h-screen bg-surface-canvas px-4 py-10 sm:px-6">
      <div className="mx-auto max-w-3xl">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-agri-700">
              Farmer Onboarding
            </p>
            <h1 className="font-display text-2xl font-bold text-forest-950">
              Set up your Farmer Profile &amp; First Farm
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Tailors Karnataka crop, weather, soil, and mandi advisories to
              your land.
            </p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="inline-flex items-center gap-1.5 rounded-lg border border-border-subtle bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-surface-muted"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>Sign Out</span>
          </button>
        </div>

        {serverError && (
          <div
            role="alert"
            className="mb-6 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <span>{serverError}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate className="space-y-6">
          {/* Farmer Profile Section */}
          <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
            <div className="mb-4 flex items-center gap-2 border-b border-border-subtle pb-3">
              <User className="h-4 w-4 text-agri-700" />
              <h2 className="font-display text-base font-bold text-forest-950">
                1. Farmer Details
              </h2>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Full Name *
                </label>
                <input
                  type="text"
                  value={profileForm.full_name}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, full_name: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
                {errors.full_name && (
                  <p className="mt-1 text-xs text-rose-600">{errors.full_name}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Email (Verified Account)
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
                  Phone Number (Optional)
                </label>
                <input
                  type="tel"
                  value={profileForm.phone}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, phone: e.target.value }))
                  }
                  placeholder="+91 98450 12345"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  {t("onboarding.preferredLanguage")}
                </label>
                <select
                  value={profileForm.preferred_language}
                  onChange={(e) => {
                    const nextLang = e.target.value;
                    setProfileForm((p) => ({
                      ...p,
                      preferred_language: nextLang,
                    }));
                    setLanguage(nextLang, { persistToProfile: false });
                  }}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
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
                  State *
                </label>
                <input
                  type="text"
                  value={profileForm.state}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, state: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
                {errors.state && (
                  <p className="mt-1 text-xs text-rose-600">{errors.state}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  District *
                </label>
                <select
                  value={profileForm.district}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, district: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                >
                  {KARNATAKA_DISTRICTS.map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
                {errors.district && (
                  <p className="mt-1 text-xs text-rose-600">{errors.district}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Taluk (Optional)
                </label>
                <input
                  type="text"
                  value={profileForm.taluk}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, taluk: e.target.value }))
                  }
                  placeholder="e.g., Malavalli"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Village *
                </label>
                <input
                  type="text"
                  value={profileForm.village}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, village: e.target.value }))
                  }
                  placeholder="e.g., Kiragavalu"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
                {errors.village && (
                  <p className="mt-1 text-xs text-rose-600">{errors.village}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Farming Experience (Years) *
                </label>
                <input
                  type="number"
                  min="0"
                  max="90"
                  value={profileForm.farming_experience_years}
                  onChange={(e) =>
                    setProfileForm((p) => ({
                      ...p,
                      farming_experience_years: e.target.value,
                    }))
                  }
                  placeholder="e.g., 10"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
                {errors.farming_experience_years && (
                  <p className="mt-1 text-xs text-rose-600">
                    {errors.farming_experience_years}
                  </p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Farmer Category (Optional)
                </label>
                <select
                  value={profileForm.farmer_category}
                  onChange={(e) =>
                    setProfileForm((p) => ({
                      ...p,
                      farmer_category: e.target.value,
                    }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                >
                  {FARMER_CATEGORIES.map((cat) => (
                    <option key={cat.value} value={cat.value}>
                      {cat.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </section>

          {/* Farm Details Section */}
          <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
            <div className="mb-4 flex items-center gap-2 border-b border-border-subtle pb-3">
              <LandPlot className="h-4 w-4 text-agri-700" />
              <h2 className="font-display text-base font-bold text-forest-950">
                2. Initial Farm Details
              </h2>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Farm Name *
                </label>
                <input
                  type="text"
                  value={farmForm.name}
                  onChange={(e) =>
                    setFarmForm((f) => ({ ...f, name: e.target.value }))
                  }
                  placeholder="e.g., Cauvery Canal Plot"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
                {errors.farm_name && (
                  <p className="mt-1 text-xs text-rose-600">{errors.farm_name}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Land Area *
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  value={farmForm.land_area}
                  onChange={(e) =>
                    setFarmForm((f) => ({ ...f, land_area: e.target.value }))
                  }
                  placeholder="e.g., 2.5"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
                {errors.land_area && (
                  <p className="mt-1 text-xs text-rose-600">{errors.land_area}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Area Unit *
                </label>
                <select
                  value={farmForm.area_unit}
                  onChange={(e) =>
                    setFarmForm((f) => ({ ...f, area_unit: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                >
                  {AREA_UNITS.map((u) => (
                    <option key={u.value} value={u.value}>
                      {u.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Location / Landmark *
                </label>
                <input
                  type="text"
                  value={farmForm.location}
                  onChange={(e) =>
                    setFarmForm((f) => ({ ...f, location: e.target.value }))
                  }
                  placeholder="e.g., Near Kiragavalu Main Canal, Malavalli"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
                {errors.location && (
                  <p className="mt-1 text-xs text-rose-600">{errors.location}</p>
                )}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Soil Type (If Known)
                </label>
                <select
                  value={farmForm.soil_type}
                  onChange={(e) =>
                    setFarmForm((f) => ({ ...f, soil_type: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                >
                  <option value="">Not sure / Skip for now</option>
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
                  value={farmForm.irrigation_type}
                  onChange={(e) =>
                    setFarmForm((f) => ({
                      ...f,
                      irrigation_type: e.target.value,
                    }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                >
                  {IRRIGATION_TYPES.map((irr) => (
                    <option key={irr.value} value={irr.value}>
                      {irr.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Latitude (Optional)
                </label>
                <input
                  type="number"
                  step="0.000001"
                  value={farmForm.latitude}
                  onChange={(e) =>
                    setFarmForm((f) => ({ ...f, latitude: e.target.value }))
                  }
                  placeholder="e.g., 12.5218"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Longitude (Optional)
                </label>
                <input
                  type="number"
                  step="0.000001"
                  value={farmForm.longitude}
                  onChange={(e) =>
                    setFarmForm((f) => ({ ...f, longitude: e.target.value }))
                  }
                  placeholder="e.g., 76.8951"
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-2 text-sm outline-none focus:border-agri-600 focus:ring-2 focus:ring-agri-100"
                />
              </div>
              {errors.coordinates && (
                <p className="sm:col-span-2 text-xs text-rose-600">
                  {errors.coordinates}
                </p>
              )}
            </div>
          </section>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-5 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-forest-800 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Saving Onboarding Profile...</span>
              </>
            ) : (
              <>
                <CheckCircle2 className="h-4 w-4 text-agri-400" />
                <span>Complete Onboarding &amp; Open Dashboard</span>
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
