import {
  AlertCircle,
  Award,
  Building2,
  Calendar,
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  FileText,
  Filter,
  HelpCircle,
  History,
  Info,
  Landmark,
  Loader2,
  MapPin,
  Phone,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  Sprout,
  X,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { StatusBadge } from "../components/StatusBadge";
import { KARNATAKA_DISTRICTS } from "../config/karnatakaOptions";
import {
  checkSchemeEligibility,
  getMyEligibility,
  getRskGuidance,
  getSchemeCategories,
  getSchemeDetail,
  listSchemes,
} from "../services/schemeService";

const STATUS_BADGE_MAP = {
  active: { label: "Active", tone: "success" },
  upcoming: { label: "Upcoming", tone: "warning" },
  closed: { label: "Closed", tone: "error" },
  requires_confirmation: { label: "Confirm Status", tone: "warning" },
};

const ELIGIBILITY_BADGE_MAP = {
  likely_eligible: { label: "Likely Eligible", tone: "success" },
  additional_info_required: { label: "Additional Information Required", tone: "warning" },
  likely_not_eligible: { label: "Likely Not Eligible", tone: "error" },
  verification_required: { label: "Eligibility Verification Required", tone: "warning" },
};

function formatDate(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" });
}

function SchemeDetailModal({ scheme, loading, onClose, onCheckEligibility }) {
  if (!scheme && !loading) return null;

  const badge = scheme
    ? STATUS_BADGE_MAP[scheme.status] || { label: scheme.status, tone: "neutral" }
    : null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
    >
      <div className="relative flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-2xl border border-border-subtle bg-white shadow-2xl">
        <div className="flex items-start justify-between gap-4 border-b border-border-subtle bg-forest-950 px-6 py-4 text-white">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="rounded-full bg-white/15 px-2.5 py-0.5 text-[11px] font-semibold">
                {scheme?.scheme_type === "central"
                  ? "Central Government"
                  : "Karnataka Government"}
              </span>
              {scheme?.scheme_code && (
                <span className="rounded-full bg-agri-500/20 px-2.5 py-0.5 text-[11px] font-semibold text-agri-200">
                  {scheme.scheme_code}
                </span>
              )}
              {badge && <StatusBadge label={badge.label} tone={badge.tone} />}
            </div>
            <h2 className="mt-2 font-display text-lg font-bold leading-snug">
              {loading ? "Loading scheme details..." : scheme.scheme_name}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close scheme details"
            className="rounded-lg p-1.5 text-slate-300 transition hover:bg-white/10 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-6 text-sm text-slate-700">
          {loading ? (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="h-7 w-7 animate-spin text-agri-600" />
            </div>
          ) : (
            <>
              {scheme.status_note && (
                <div className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                  <div>
                    <p className="font-semibold">Verification &amp; Status Note</p>
                    <p className="mt-0.5">{scheme.status_note}</p>
                    {scheme.last_verified_at && (
                      <p className="mt-1 text-[11px] text-amber-800">
                        Catalog last checked: {formatDate(scheme.last_verified_at)}
                      </p>
                    )}
                  </div>
                </div>
              )}

              <section>
                <h3 className="font-display text-sm font-bold text-forest-950">
                  1. Scheme Overview
                </h3>
                <p className="mt-1.5 leading-relaxed">{scheme.description}</p>
              </section>

              {scheme.objectives?.length > 0 && (
                <section>
                  <h3 className="font-display text-sm font-bold text-forest-950">
                    2. Objectives
                  </h3>
                  <ul className="mt-1.5 list-disc space-y-1 pl-5">
                    {scheme.objectives.map((obj, idx) => (
                      <li key={idx}>{obj}</li>
                    ))}
                  </ul>
                </section>
              )}

              <section className="rounded-xl border border-agri-200 bg-agri-50/70 p-4">
                <h3 className="font-display text-sm font-bold text-forest-950">
                  3. Benefits
                </h3>
                <p className="mt-1 text-slate-800">{scheme.benefits}</p>
                {scheme.benefit_highlights?.length > 0 && (
                  <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-forest-900">
                    {scheme.benefit_highlights.map((bh, idx) => (
                      <li key={idx}>{bh}</li>
                    ))}
                  </ul>
                )}
              </section>

              <section>
                <h3 className="font-display text-sm font-bold text-forest-950">
                  4. Eligibility Criteria
                </h3>
                <p className="mt-1.5 leading-relaxed">{scheme.eligibility_criteria}</p>
              </section>

              {scheme.required_documents?.length > 0 && (
                <section>
                  <h3 className="font-display text-sm font-bold text-forest-950">
                    5. Required Documents
                  </h3>
                  <ul className="mt-1.5 grid gap-1.5 sm:grid-cols-2">
                    {scheme.required_documents.map((doc, idx) => (
                      <li
                        key={idx}
                        className="flex items-start gap-2 rounded-lg border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
                      >
                        <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-agri-700" />
                        <span>{doc}</span>
                      </li>
                    ))}
                  </ul>
                </section>
              )}

              {scheme.application_process?.length > 0 && (
                <section>
                  <h3 className="font-display text-sm font-bold text-forest-950">
                    6. Application Process
                  </h3>
                  <ol className="mt-1.5 list-decimal space-y-1.5 pl-5">
                    {scheme.application_process.map((step, idx) => (
                      <li key={idx}>{step}</li>
                    ))}
                  </ol>
                </section>
              )}

              <section className="grid gap-3 sm:grid-cols-2">
                <div className="rounded-xl border border-border-subtle bg-surface-canvas p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-forest-950">
                    <Calendar className="h-3.5 w-3.5 text-agri-700" />
                    <span>7. Application Deadlines</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">
                    {scheme.application_deadline ||
                      "Confirm seasonal deadlines on the official government portal."}
                  </p>
                </div>
                <div className="rounded-xl border border-border-subtle bg-surface-canvas p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-bold text-forest-950">
                    <Landmark className="h-3.5 w-3.5 text-agri-700" />
                    <span>8. Official Government Portal</span>
                  </div>
                  <a
                    href={scheme.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-1 inline-flex items-center gap-1 break-all text-xs font-semibold text-agri-700 underline"
                  >
                    <span>{scheme.official_url}</span>
                    <ExternalLink className="h-3 w-3 shrink-0" />
                  </a>
                </div>
              </section>

              {scheme.faqs?.length > 0 && (
                <section>
                  <h3 className="flex items-center gap-1.5 font-display text-sm font-bold text-forest-950">
                    <HelpCircle className="h-4 w-4 text-agri-700" />
                    <span>9. Frequently Asked Questions</span>
                  </h3>
                  <div className="mt-2 space-y-2">
                    {scheme.faqs.map((faq, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-border-subtle bg-surface-canvas p-3"
                      >
                        <p className="text-xs font-bold text-forest-950">{faq.question}</p>
                        <p className="mt-1 text-xs text-slate-600">{faq.answer}</p>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}
        </div>

        {scheme && !loading && (
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border-subtle bg-surface-canvas px-6 py-3.5">
            <button
              type="button"
              onClick={() => {
                onClose();
                onCheckEligibility(scheme);
              }}
              className="inline-flex items-center gap-2 rounded-xl border border-forest-900/20 bg-white px-4 py-2 text-xs font-semibold text-forest-950 transition hover:bg-agri-50"
            >
              <ClipboardCheck className="h-4 w-4 text-agri-700" />
              <span>Check My Eligibility</span>
            </button>
            <a
              href={scheme.official_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white transition hover:bg-forest-800"
            >
              <span>Apply Now on Official Portal</span>
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        )}
      </div>
    </div>
  );
}

export function SchemesPage() {
  const [activeTab, setActiveTab] = useState("browse");

  // Catalog & Filters
  const [schemes, setSchemes] = useState([]);
  const [stats, setStats] = useState({
    total_schemes: 0,
    central_schemes: 0,
    state_schemes: 0,
    matching_profile_count: 0,
  });
  const [facets, setFacets] = useState({
    categories: [],
    crop_categories: [],
    farming_categories: [],
    landholding_categories: [],
    statuses: [],
  });
  const [filters, setFilters] = useState({
    q: "",
    scheme_type: "",
    crop_category: "",
    farming_category: "",
    landholding_category: "",
    status: "",
    profile_match_only: false,
  });
  const [loadingSchemes, setLoadingSchemes] = useState(true);
  const [schemesError, setSchemesError] = useState("");

  // Detail Modal
  const [selectedScheme, setSelectedScheme] = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  // Eligibility Checker
  const [eligibilityForm, setEligibilityForm] = useState({
    scheme_id: "",
    state: "Karnataka",
    district: "",
    taluk: "",
    landholding_acres: "",
    landholding_category: "",
    ownership_status: "",
    crop_type: "",
    farming_category: "",
    irrigation_available: "",
    has_fruits_id: "",
    is_cooperative_member: "",
    additional_notes: "",
    use_ai_guidance: true,
  });
  const [prefillInfo, setPrefillInfo] = useState(null);
  const [eligibilityResults, setEligibilityResults] = useState(null);
  const [savedChecks, setSavedChecks] = useState([]);
  const [checkingEligibility, setCheckingEligibility] = useState(false);
  const [eligibilityError, setEligibilityError] = useState("");

  // RSK Directory
  const [rskDistrict, setRskDistrict] = useState("");
  const [rskTaluk, setRskTaluk] = useState("");
  const [rskData, setRskData] = useState(null);
  const [loadingRsk, setLoadingRsk] = useState(false);

  const loadFacetsAndEligibility = useCallback(async () => {
    try {
      const [catRes, myEligRes] = await Promise.all([
        getSchemeCategories(),
        getMyEligibility(),
      ]);
      setFacets(catRes);
      setSavedChecks(myEligRes.items || []);
      if (myEligRes.profile_prefill) {
        const p = myEligRes.profile_prefill;
        setPrefillInfo(p);
        setEligibilityForm((prev) => ({
          ...prev,
          state: prev.state || p.state || "Karnataka",
          district: prev.district || p.district || "",
          taluk: prev.taluk || p.taluk || "",
          landholding_acres:
            prev.landholding_acres !== ""
              ? prev.landholding_acres
              : p.landholding_acres ?? "",
          landholding_category: prev.landholding_category || p.landholding_category || "",
          crop_type:
            prev.crop_type || (p.crop_types?.length ? p.crop_types.join(", ") : ""),
          irrigation_available:
            prev.irrigation_available !== ""
              ? prev.irrigation_available
              : p.irrigation_available === null || p.irrigation_available === undefined
              ? ""
              : String(p.irrigation_available),
        }));
        if (p.district) {
          setRskDistrict((prev) => prev || p.district);
        }
        if (p.taluk) {
          setRskTaluk((prev) => prev || p.taluk);
        }
      }
    } catch {
      // Non-fatal; browse tab handles primary error reporting
    }
  }, []);

  const fetchSchemes = useCallback(async () => {
    setLoadingSchemes(true);
    setSchemesError("");
    try {
      const params = {};
      if (filters.q.trim()) params.q = filters.q.trim();
      if (filters.scheme_type) params.scheme_type = filters.scheme_type;
      if (filters.crop_category) params.crop_category = filters.crop_category;
      if (filters.farming_category) params.farming_category = filters.farming_category;
      if (filters.landholding_category)
        params.landholding_category = filters.landholding_category;
      if (filters.status) params.status = filters.status;
      if (filters.profile_match_only) params.profile_match_only = true;

      const data = await listSchemes(params);
      setSchemes(data.items || []);
      if (data.stats) setStats(data.stats);
    } catch (err) {
      setSchemesError(err?.message || "Unable to load government schemes.");
    } finally {
      setLoadingSchemes(false);
    }
  }, [filters]);

  useEffect(() => {
    loadFacetsAndEligibility();
  }, [loadFacetsAndEligibility]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      fetchSchemes();
    }, 180);
    return () => window.clearTimeout(timer);
  }, [fetchSchemes]);

  const fetchRsk = useCallback(async (districtVal, talukVal) => {
    setLoadingRsk(true);
    try {
      const data = await getRskGuidance({
        district: districtVal || undefined,
        taluk: talukVal || undefined,
      });
      setRskData(data);
    } catch {
      // keep existing
    } finally {
      setLoadingRsk(false);
    }
  }, []);

  useEffect(() => {
    if (activeTab === "rsk") {
      fetchRsk(rskDistrict, rskTaluk);
    }
  }, [activeTab, rskDistrict, rskTaluk, fetchRsk]);

  const openSchemeDetail = async (schemeId) => {
    setLoadingDetail(true);
    setSelectedScheme(null);
    try {
      const detail = await getSchemeDetail(schemeId);
      setSelectedScheme(detail);
    } catch (err) {
      setSchemesError(err?.message || "Unable to load scheme details.");
    } finally {
      setLoadingDetail(false);
    }
  };

  const handleOpenEligibilityForScheme = (scheme) => {
    setEligibilityForm((prev) => ({
      ...prev,
      scheme_id: scheme ? scheme.id : "",
    }));
    setActiveTab("eligibility");
  };

  const handleRunEligibilityCheck = async (e) => {
    e.preventDefault();
    setEligibilityError("");
    setCheckingEligibility(true);
    try {
      const payload = {
        scheme_id: eligibilityForm.scheme_id || null,
        state: eligibilityForm.state.trim() || null,
        district: eligibilityForm.district.trim() || null,
        taluk: eligibilityForm.taluk.trim() || null,
        landholding_acres:
          eligibilityForm.landholding_acres !== ""
            ? Number(eligibilityForm.landholding_acres)
            : null,
        landholding_category: eligibilityForm.landholding_category || null,
        ownership_status: eligibilityForm.ownership_status || null,
        crop_type: eligibilityForm.crop_type.trim() || null,
        farming_category: eligibilityForm.farming_category || null,
        irrigation_available:
          eligibilityForm.irrigation_available === ""
            ? null
            : eligibilityForm.irrigation_available === "true",
        has_fruits_id:
          eligibilityForm.has_fruits_id === ""
            ? null
            : eligibilityForm.has_fruits_id === "true",
        is_cooperative_member:
          eligibilityForm.is_cooperative_member === ""
            ? null
            : eligibilityForm.is_cooperative_member === "true",
        additional_notes: eligibilityForm.additional_notes.trim() || null,
        use_ai_guidance: Boolean(eligibilityForm.use_ai_guidance),
      };

      const res = await checkSchemeEligibility(payload);
      setEligibilityResults(res);
      const historyRes = await getMyEligibility();
      setSavedChecks(historyRes.items || []);
    } catch (err) {
      setEligibilityError(
        err?.message || "Unable to complete eligibility evaluation. Please try again.",
      );
    } finally {
      setCheckingEligibility(false);
    }
  };

  const clearFilters = () => {
    setFilters({
      q: "",
      scheme_type: "",
      crop_category: "",
      farming_category: "",
      landholding_category: "",
      status: "",
      profile_match_only: false,
    });
  };

  return (
    <div className="space-y-6">
      {/* A. Overview KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Total Schemes
            </span>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
              <Award className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-3 font-display text-2xl font-bold text-forest-950">
            {stats.total_schemes}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Verified Central &amp; Karnataka catalog
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setActiveTab("browse");
            setFilters((prev) => ({
              ...prev,
              scheme_type: prev.scheme_type === "central" ? "" : "central",
            }));
          }}
          className="rounded-2xl border border-border-subtle bg-white p-5 text-left shadow-[var(--shadow-card)] transition hover:border-agri-500"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Central Govt
            </span>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-forest-900 text-agri-400">
              <Landmark className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-3 font-display text-2xl font-bold text-forest-950">
            {stats.central_schemes}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            PM-KISAN, PMFBY, KCC, PMKSY &amp; more
          </p>
        </button>

        <button
          type="button"
          onClick={() => {
            setActiveTab("browse");
            setFilters((prev) => ({
              ...prev,
              scheme_type: prev.scheme_type === "state" ? "" : "state",
            }));
          }}
          className="rounded-2xl border border-border-subtle bg-white p-5 text-left shadow-[var(--shadow-card)] transition hover:border-agri-500"
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Karnataka State
            </span>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
              <Building2 className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-3 font-display text-2xl font-bold text-forest-950">
            {stats.state_schemes}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Raitha Siri, Krishi Bhagya, Bhoochetana
          </p>
        </button>

        <button
          type="button"
          onClick={() => {
            setActiveTab("browse");
            setFilters((prev) => ({
              ...prev,
              profile_match_only: !prev.profile_match_only,
            }));
          }}
          className={`rounded-2xl border p-5 text-left shadow-[var(--shadow-card)] transition ${
            filters.profile_match_only
              ? "border-agri-600 bg-agri-50/70"
              : "border-border-subtle bg-white hover:border-agri-500"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Profile Matches
            </span>
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-100 text-agri-700">
              <Sprout className="h-4 w-4" />
            </span>
          </div>
          <p className="mt-3 font-display text-2xl font-bold text-forest-950">
            {stats.matching_profile_count}
          </p>
          <p className="mt-1 text-xs text-agri-700 font-medium">
            {filters.profile_match_only ? "Showing profile matches" : "Click to filter matches"}
          </p>
        </button>
      </div>

      {/* Section Navigation Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border-subtle bg-white p-2 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setActiveTab("browse")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              activeTab === "browse"
                ? "bg-forest-900 text-white"
                : "text-slate-700 hover:bg-surface-canvas"
            }`}
          >
            <Award className="h-4 w-4" />
            <span>Scheme Directory</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("eligibility")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              activeTab === "eligibility"
                ? "bg-forest-900 text-white"
                : "text-slate-700 hover:bg-surface-canvas"
            }`}
          >
            <Sparkles className="h-4 w-4" />
            <span>AI Eligibility Checker</span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("rsk")}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-semibold transition ${
              activeTab === "rsk"
                ? "bg-forest-900 text-white"
                : "text-slate-700 hover:bg-surface-canvas"
            }`}
          >
            <MapPin className="h-4 w-4" />
            <span>Raitha Samparka Kendra (RSK)</span>
          </button>
        </div>

        <p className="px-2 text-[11px] text-slate-500">
          Verified against official Central &amp; Karnataka portals
        </p>
      </div>

      {/* TAB 1: SCHEME DIRECTORY */}
      {activeTab === "browse" && (
        <div className="space-y-5">
          {/* B. Search & Multi-Facet Filters */}
          <div className="rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)]">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-forest-950">
                <Filter className="h-3.5 w-3.5 text-agri-700" />
                <span>Search &amp; Filter Schemes</span>
              </div>
              <button
                type="button"
                onClick={clearFilters}
                className="text-xs font-semibold text-agri-700 hover:underline"
              >
                Reset Filters
              </button>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
              <div className="relative lg:col-span-2">
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={filters.q}
                  onChange={(e) => setFilters((p) => ({ ...p, q: e.target.value }))}
                  placeholder="Search scheme, crop, subsidy..."
                  className="w-full rounded-xl border border-border-subtle bg-surface-canvas py-2 pl-9 pr-3 text-xs text-slate-900 outline-none focus:border-agri-600 focus:bg-white"
                />
              </div>

              <select
                aria-label="Government level"
                value={filters.scheme_type}
                onChange={(e) =>
                  setFilters((p) => ({ ...p, scheme_type: e.target.value }))
                }
                className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-800 outline-none focus:border-agri-600"
              >
                <option value="">All Gov Levels</option>
                <option value="central">Central Government</option>
                <option value="state">Karnataka State</option>
              </select>

              <select
                aria-label="Crop category"
                value={filters.crop_category}
                onChange={(e) =>
                  setFilters((p) => ({ ...p, crop_category: e.target.value }))
                }
                className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-800 outline-none focus:border-agri-600"
              >
                <option value="">All Crop Categories</option>
                {facets.crop_categories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>

              <select
                aria-label="Farming category"
                value={filters.farming_category}
                onChange={(e) =>
                  setFilters((p) => ({ ...p, farming_category: e.target.value }))
                }
                className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-800 outline-none focus:border-agri-600"
              >
                <option value="">All Farming Types</option>
                {facets.farming_categories.map((f) => (
                  <option key={f} value={f}>
                    {f.charAt(0).toUpperCase() + f.slice(1)}
                  </option>
                ))}
              </select>

              <select
                aria-label="Landholding category"
                value={filters.landholding_category}
                onChange={(e) =>
                  setFilters((p) => ({ ...p, landholding_category: e.target.value }))
                }
                className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-800 outline-none focus:border-agri-600"
              >
                <option value="">All Landholdings</option>
                <option value="marginal">Marginal (&lt; 1 ha)</option>
                <option value="small">Small (1–2 ha)</option>
                <option value="semi_medium">Semi-Medium (2–4 ha)</option>
                <option value="medium">Medium (4–10 ha)</option>
                <option value="large">Large (&gt; 10 ha)</option>
              </select>
            </div>

            <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-medium text-slate-500">Status:</span>
                {[
                  { value: "", label: "All" },
                  { value: "active", label: "Active" },
                  { value: "requires_confirmation", label: "Confirm Status" },
                  { value: "upcoming", label: "Upcoming" },
                  { value: "closed", label: "Closed" },
                ].map((opt) => (
                  <button
                    key={opt.value || "all"}
                    type="button"
                    onClick={() => setFilters((p) => ({ ...p, status: opt.value }))}
                    className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                      filters.status === opt.value
                        ? "bg-forest-900 text-white"
                        : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>

              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-forest-950">
                <input
                  type="checkbox"
                  checked={filters.profile_match_only}
                  onChange={(e) =>
                    setFilters((p) => ({ ...p, profile_match_only: e.target.checked }))
                  }
                  className="h-4 w-4 rounded border-slate-300 text-agri-600 focus:ring-agri-600"
                />
                <span>Only schemes matching my AGRONEX profile</span>
              </label>
            </div>
          </div>

          {/* C. Scheme Cards Grid */}
          {loadingSchemes ? (
            <div className="grid gap-4 md:grid-cols-2">
              {[1, 2, 3, 4].map((n) => (
                <div
                  key={n}
                  className="h-64 animate-pulse rounded-2xl bg-surface-muted"
                />
              ))}
            </div>
          ) : schemesError ? (
            <div className="rounded-2xl border border-rose-200 bg-white p-8 text-center shadow-[var(--shadow-card)]">
              <AlertCircle className="mx-auto h-9 w-9 text-rose-600" />
              <p className="mt-2 text-sm font-semibold text-slate-900">{schemesError}</p>
              <button
                type="button"
                onClick={fetchSchemes}
                className="mt-4 inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                <span>Retry</span>
              </button>
            </div>
          ) : schemes.length === 0 ? (
            <div className="rounded-2xl border border-border-subtle bg-white p-10 text-center shadow-[var(--shadow-card)]">
              <Award className="mx-auto h-10 w-10 text-slate-400" />
              <h3 className="mt-3 font-display text-base font-bold text-forest-950">
                No Matching Schemes Found
              </h3>
              <p className="mt-1 text-xs text-slate-500">
                Try clearing or broadening your search filters.
              </p>
              <button
                type="button"
                onClick={clearFilters}
                className="mt-4 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white"
              >
                Show All Schemes
              </button>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {schemes.map((scheme) => {
                const badge = STATUS_BADGE_MAP[scheme.status] || {
                  label: scheme.status,
                  tone: "neutral",
                };
                return (
                  <article
                    key={scheme.id}
                    className="flex flex-col justify-between rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] transition hover:border-agri-500/60"
                  >
                    <div>
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                              scheme.scheme_type === "central"
                                ? "bg-forest-900 text-agri-300"
                                : "bg-agri-100 text-forest-950"
                            }`}
                          >
                            {scheme.scheme_type === "central"
                              ? "Central Govt"
                              : "Karnataka State"}
                          </span>
                          <span className="rounded-full bg-surface-canvas px-2.5 py-0.5 text-[11px] font-medium text-slate-600">
                            {scheme.category}
                          </span>
                        </div>
                        <StatusBadge label={badge.label} tone={badge.tone} />
                      </div>

                      <h3 className="mt-3 font-display text-base font-bold text-forest-950">
                        {scheme.scheme_name}
                      </h3>
                      <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                        {scheme.short_description}
                      </p>

                      {scheme.profile_match && (
                        <div className="mt-3 flex items-center gap-1.5 rounded-lg bg-emerald-50 px-2.5 py-1.5 text-[11px] font-medium text-emerald-800">
                          <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                          <span>
                            Profile Match: {scheme.profile_match_reasons.join(" · ")}
                          </span>
                        </div>
                      )}

                      <div className="mt-3 space-y-2 rounded-xl border border-border-subtle bg-surface-canvas p-3 text-xs">
                        <div>
                          <span className="font-bold text-forest-950">Main Benefits: </span>
                          <span className="text-slate-700">{scheme.benefits}</span>
                        </div>
                        <div>
                          <span className="font-bold text-forest-950">Eligibility Summary: </span>
                          <span className="line-clamp-2 text-slate-600">
                            {scheme.eligibility_criteria}
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle pt-3.5">
                      <button
                        type="button"
                        onClick={() => openSchemeDetail(scheme.id)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-forest-800"
                      >
                        <FileText className="h-3.5 w-3.5" />
                        <span>View Details</span>
                      </button>

                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => handleOpenEligibilityForScheme(scheme)}
                          className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3 py-2 text-xs font-semibold text-forest-950 transition hover:bg-agri-50"
                        >
                          <ClipboardCheck className="h-3.5 w-3.5 text-agri-700" />
                          <span>Check Eligibility</span>
                        </button>
                        <a
                          href={scheme.official_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          title="Open official portal in new tab"
                          className="inline-flex items-center justify-center rounded-xl border border-border-subtle bg-surface-canvas p-2 text-slate-600 transition hover:text-forest-950"
                        >
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: AI-POWERED ELIGIBILITY CHECKER */}
      {activeTab === "eligibility" && (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left: Form */}
          <form
            onSubmit={handleRunEligibilityCheck}
            className="space-y-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-5"
          >
            <div className="flex items-start gap-2.5">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
                <Sparkles className="h-4 w-4" />
              </span>
              <div>
                <h2 className="font-display text-base font-bold text-forest-950">
                  Preliminary Scheme Eligibility Checker
                </h2>
                <p className="text-xs text-slate-500">
                  Pre-filled from your AGRONEX profile &amp; farms. Fill in missing
                  scheme-specific details below.
                </p>
              </div>
            </div>

            {prefillInfo && (
              <div className="rounded-xl border border-agri-200 bg-agri-50/70 p-3 text-xs text-forest-950">
                <p className="font-semibold">Detected from your AGRONEX account:</p>
                <p className="mt-1 text-slate-700">
                  Location: {prefillInfo.district || "Not set"}
                  {prefillInfo.taluk ? `, ${prefillInfo.taluk}` : ""} · Total Land:{" "}
                  {prefillInfo.landholding_acres != null
                    ? `${prefillInfo.landholding_acres} acres`
                    : "Not set"}{" "}
                  · Crops:{" "}
                  {prefillInfo.crop_types?.length
                    ? prefillInfo.crop_types.join(", ")
                    : "None saved"}
                </p>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-forest-950">
                Target Scheme (optional — leave blank to screen all schemes)
              </label>
              <select
                value={eligibilityForm.scheme_id}
                onChange={(e) =>
                  setEligibilityForm((p) => ({ ...p, scheme_id: e.target.value }))
                }
                className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
              >
                <option value="">All Verified Schemes ({stats.total_schemes})</option>
                {schemes.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.scheme_name}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  District
                </label>
                <select
                  value={eligibilityForm.district}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({ ...p, district: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                >
                  <option value="">Select District</option>
                  {KARNATAKA_DISTRICTS.map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Taluk
                </label>
                <input
                  type="text"
                  value={eligibilityForm.taluk}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({ ...p, taluk: e.target.value }))
                  }
                  placeholder="e.g., Thirthahalli"
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                />
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Landholding Size (Acres)
                </label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={eligibilityForm.landholding_acres}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({
                      ...p,
                      landholding_acres: e.target.value,
                    }))
                  }
                  placeholder="e.g., 2.5"
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Ownership / Tenancy Status
                </label>
                <select
                  value={eligibilityForm.ownership_status}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({
                      ...p,
                      ownership_status: e.target.value,
                    }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                >
                  <option value="">Select status</option>
                  <option value="owner">Land Owner (RTC / Pahani in name)</option>
                  <option value="tenant">Tenant Farmer (Registered Lease)</option>
                  <option value="sharecropper">Sharecropper / Oral Lessee</option>
                </select>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Crop Type(s)
                </label>
                <input
                  type="text"
                  value={eligibilityForm.crop_type}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({ ...p, crop_type: e.target.value }))
                  }
                  placeholder="e.g., Ragi, Paddy, Arecanut"
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Farming Category
                </label>
                <select
                  value={eligibilityForm.farming_category}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({
                      ...p,
                      farming_category: e.target.value,
                    }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                >
                  <option value="">Select category</option>
                  <option value="rainfed">Rainfed</option>
                  <option value="dryland">Dryland</option>
                  <option value="irrigated">Irrigated</option>
                  <option value="organic">Organic / Natural</option>
                </select>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-3">
              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Water / Irrigation?
                </label>
                <select
                  value={eligibilityForm.irrigation_available}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({
                      ...p,
                      irrigation_available: e.target.value,
                    }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                >
                  <option value="">Unsure</option>
                  <option value="true">Yes (Well/Borewell/Canal)</option>
                  <option value="false">No (Purely Rainfed)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  FRUITS ID?
                </label>
                <select
                  value={eligibilityForm.has_fruits_id}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({ ...p, has_fruits_id: e.target.value }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                >
                  <option value="">Unsure</option>
                  <option value="true">Yes, registered</option>
                  <option value="false">No / Not yet</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Co-op Member?
                </label>
                <select
                  value={eligibilityForm.is_cooperative_member}
                  onChange={(e) =>
                    setEligibilityForm((p) => ({
                      ...p,
                      is_cooperative_member: e.target.value,
                    }))
                  }
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                >
                  <option value="">Unsure</option>
                  <option value="true">Yes (PACS/Dairy)</option>
                  <option value="false">No</option>
                </select>
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs text-slate-700">
              <input
                type="checkbox"
                checked={eligibilityForm.use_ai_guidance}
                onChange={(e) =>
                  setEligibilityForm((p) => ({
                    ...p,
                    use_ai_guidance: e.target.checked,
                  }))
                }
                className="h-4 w-4 rounded border-slate-300 text-agri-600"
              />
              <span>Include Gemini AI plain-language explanation (rules remain source of truth)</span>
            </label>

            {eligibilityError && (
              <div className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                <span>{eligibilityError}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={checkingEligibility}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-forest-900 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-forest-800 disabled:opacity-60"
            >
              {checkingEligibility ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Evaluating Scheme Rules &amp; Generating Guidance...</span>
                </>
              ) : (
                <>
                  <ShieldCheck className="h-4 w-4 text-agri-400" />
                  <span>Check Eligibility</span>
                </>
              )}
            </button>
          </form>

          {/* Right: Results + Saved History */}
          <div className="space-y-5 lg:col-span-7">
            {eligibilityResults ? (
              <div className="space-y-4">
                <div className="flex items-start gap-2.5 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-950">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                  <div>
                    <p className="font-bold">Preliminary Eligibility Disclaimer</p>
                    <p className="mt-0.5">{eligibilityResults.preliminary_notice}</p>
                  </div>
                </div>

                <div className="space-y-3">
                  {eligibilityResults.results.map((item) => {
                    const badge = ELIGIBILITY_BADGE_MAP[item.eligibility_status] || {
                      label: item.status_label,
                      tone: "neutral",
                    };
                    return (
                      <div
                        key={item.scheme_id}
                        className="rounded-2xl border border-border-subtle bg-white p-4 shadow-[var(--shadow-card)]"
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <h3 className="font-display text-sm font-bold text-forest-950">
                              {item.scheme_name}
                            </h3>
                            <p className="text-[11px] text-slate-500">
                              {item.scheme_type === "central"
                                ? "Central Government"
                                : "Karnataka State"}
                              {item.ai_guidance_used ? " · Gemini AI Explanation" : " · Rule Engine"}
                            </p>
                          </div>
                          <StatusBadge label={item.status_label} tone={badge.tone} />
                        </div>

                        <p className="mt-2.5 text-xs leading-relaxed text-slate-700">
                          {item.explanation}
                        </p>

                        {item.matched_criteria?.length > 0 && (
                          <div className="mt-2.5 text-xs">
                            <span className="font-semibold text-emerald-800">
                              Matched Criteria:{" "}
                            </span>
                            <span className="text-slate-600">
                              {item.matched_criteria.join(" · ")}
                            </span>
                          </div>
                        )}

                        {item.missing_requirements?.length > 0 && (
                          <div className="mt-1.5 text-xs">
                            <span className="font-semibold text-amber-800">
                              Missing / To Verify:{" "}
                            </span>
                            <span className="text-slate-600">
                              {item.missing_requirements.join(" · ")}
                            </span>
                          </div>
                        )}

                        {item.required_documents?.length > 0 && (
                          <div className="mt-3 rounded-xl bg-surface-canvas p-2.5 text-[11px] text-slate-700">
                            <span className="font-bold text-forest-950">
                              Documents Needed:{" "}
                            </span>
                            {item.required_documents.join(", ")}
                          </div>
                        )}

                        <div className="mt-3 flex flex-wrap items-center gap-3">
                          <button
                            type="button"
                            onClick={() => openSchemeDetail(item.scheme_id)}
                            className="text-xs font-semibold text-forest-900 underline"
                          >
                            View Full Scheme Details
                          </button>
                          <a
                            href={item.official_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-xs font-semibold text-agri-700 underline"
                          >
                            <span>Official Portal</span>
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ) : (
              <div className="rounded-2xl border border-border-subtle bg-white p-8 text-center shadow-[var(--shadow-card)]">
                <ClipboardCheck className="mx-auto h-10 w-10 text-agri-600" />
                <h3 className="mt-3 font-display text-base font-bold text-forest-950">
                  Run a Preliminary Eligibility Assessment
                </h3>
                <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
                  Submit the form on the left to match your farm profile against documented
                  Central and Karnataka scheme criteria, identify missing documents, and get
                  direct official application links.
                </p>
              </div>
            )}

            {/* Saved History */}
            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center gap-2 border-b border-border-subtle pb-3">
                <History className="h-4 w-4 text-agri-700" />
                <h3 className="font-display text-sm font-bold text-forest-950">
                  Saved Eligibility Checks ({savedChecks.length})
                </h3>
              </div>

              {savedChecks.length === 0 ? (
                <p className="py-4 text-center text-xs text-slate-500">
                  No saved eligibility checks yet.
                </p>
              ) : (
                <div className="mt-3 max-h-72 space-y-2 overflow-y-auto pr-1">
                  {savedChecks.slice(0, 10).map((chk) => {
                    const badge = ELIGIBILITY_BADGE_MAP[chk.eligibility_status] || {
                      label: chk.status_label,
                      tone: "neutral",
                    };
                    return (
                      <div
                        key={chk.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-border-subtle bg-surface-canvas px-3.5 py-2.5 text-xs"
                      >
                        <div className="min-w-0 flex-1">
                          <p className="truncate font-semibold text-forest-950">
                            {chk.scheme_name}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            Checked {formatDate(chk.created_at)}
                          </p>
                        </div>
                        <StatusBadge label={chk.status_label} tone={badge.tone} />
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: RAITHA SAMPARKA KENDRA (RSK) INTEGRATION */}
      {activeTab === "rsk" && (
        <div className="space-y-5">
          <div className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="font-display text-lg font-bold text-forest-950">
                  Karnataka Raitha Samparka Kendra (RSK) &amp; Official Directory
                </h2>
                <p className="mt-1 text-xs text-slate-600">
                  Select your Karnataka district and taluk to view verified Department of
                  Agriculture portals, helpline numbers, and standard hobli-level RSK services.
                </p>
              </div>
              {rskData && (
                <a
                  href={rskData.official_portal_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white transition hover:bg-forest-800"
                >
                  <span>Open Raitamitra Portal</span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
            </div>

            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Select Karnataka District
                </label>
                <select
                  value={rskDistrict}
                  onChange={(e) => {
                    setRskDistrict(e.target.value);
                    setRskTaluk("");
                  }}
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600"
                >
                  <option value="">All Karnataka Districts</option>
                  {(rskData?.available_districts || KARNATAKA_DISTRICTS).map((d) => (
                    <option key={d} value={d}>
                      {d}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-forest-950">
                  Select Taluk
                </label>
                <select
                  value={rskTaluk}
                  onChange={(e) => setRskTaluk(e.target.value)}
                  disabled={!rskDistrict}
                  className="mt-1 w-full rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs text-slate-900 outline-none focus:border-agri-600 disabled:opacity-60"
                >
                  <option value="">
                    {rskDistrict ? "All Taluks in District" : "Select a district first"}
                  </option>
                  {(rskData?.taluks_for_district || []).map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {loadingRsk && !rskData ? (
              <div className="flex items-center justify-center py-10">
                <Loader2 className="h-6 w-6 animate-spin text-agri-600" />
              </div>
            ) : (
              rskData && (
                <div className="mt-6 grid gap-5 lg:grid-cols-2">
                  <div className="space-y-3 rounded-xl border border-border-subtle bg-surface-canvas p-4">
                    <h3 className="font-display text-sm font-bold text-forest-950">
                      Available RSK Services
                      {rskDistrict
                        ? ` (${rskTaluk ? `${rskTaluk}, ` : ""}${rskDistrict})`
                        : ""}
                    </h3>
                    <ul className="space-y-2 text-xs text-slate-700">
                      {rskData.standard_rsk_services.map((srv, idx) => (
                        <li key={idx} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-agri-700" />
                          <span>{srv}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="space-y-3 rounded-xl border border-border-subtle bg-surface-canvas p-4 text-xs text-slate-700">
                    <h3 className="font-display text-sm font-bold text-forest-950">
                      Verified Department Contacts &amp; Portals
                    </h3>
                    <div className="flex items-start gap-2">
                      <Phone className="mt-0.5 h-4 w-4 shrink-0 text-agri-700" />
                      <div>
                        <p className="font-semibold text-forest-950">
                          Raitha Call Center (Toll-Free): {rskData.raitha_call_center_helpline}
                        </p>
                        <p className="text-slate-600">
                          Directorate Phones: {rskData.directorate_phones.join(" / ")}
                        </p>
                      </div>
                    </div>
                    <p>
                      <strong>State Directorate:</strong> {rskData.directorate_address}
                    </p>
                    <p>
                      <strong>Official Email:</strong> {rskData.directorate_emails.join(" · ")}
                    </p>
                    <div className="flex flex-wrap gap-2 pt-1">
                      <a
                        href={rskData.official_portal_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-white px-3 py-1.5 font-semibold text-forest-950 hover:bg-agri-50"
                      >
                        <span>Raitamitra Directory</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                      <a
                        href={rskData.fruits_portal_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-white px-3 py-1.5 font-semibold text-forest-950 hover:bg-agri-50"
                      >
                        <span>FRUITS Portal</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                      <a
                        href={rskData.samrakshane_portal_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-white px-3 py-1.5 font-semibold text-forest-950 hover:bg-agri-50"
                      >
                        <span>Samrakshane Crop Insurance</span>
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>
                  </div>
                </div>
              )
            )}

            {rskData && (
              <div className="mt-4 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <span>{rskData.verification_disclaimer}</span>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Scheme Details Modal */}
      <SchemeDetailModal
        scheme={selectedScheme}
        loading={loadingDetail}
        onClose={() => {
          setSelectedScheme(null);
          setLoadingDetail(false);
        }}
        onCheckEligibility={handleOpenEligibilityForScheme}
      />
    </div>
  );
}
