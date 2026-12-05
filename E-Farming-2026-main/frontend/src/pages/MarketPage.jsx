import {
  AlertCircle,
  BarChart3,
  CheckSquare,
  Info,
  Loader2,
  Plus,
  RefreshCw,
  Scale,
  Search,
  Square,
  Trash2,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { SpeakButton } from "../components/SpeakButton";
import { StatusBadge } from "../components/StatusBadge";
import { KARNATAKA_DISTRICTS } from "../config/karnatakaOptions";
import { useLanguage } from "../context/LanguageContext";
import {
  compareMarkets,
  fetchMarketHistory,
  fetchMarketPrices,
} from "../services/marketService";
import { formatInr } from "../utils/formatters";

const PRIORITY_COMMODITIES = [
  "",
  "Arecanut",
  "Paddy",
  "Coconut",
  "Banana",
  "Cashew",
  "Black pepper",
];

export function MarketPage() {
  const { language } = useLanguage();
  const [allowDemo, setAllowDemo] = useState(false);
  const [commodityFilter, setCommodityFilter] = useState("");
  const [stateFilter, setStateFilter] = useState("Karnataka");
  const [districtFilter, setDistrictFilter] = useState("");
  const [marketSearch, setMarketSearch] = useState("");

  const [pricesRes, setPricesRes] = useState(null);
  const [loadingPrices, setLoadingPrices] = useState(true);
  const [priceError, setPriceError] = useState("");
  const [autoBroadenedNotice, setAutoBroadenedNotice] = useState("");
  const hasAutoBroadenedRef = useRef(false);

  // Historical trend state
  const [historyCommodity, setHistoryCommodity] = useState("Arecanut");
  const [historyDays, setHistoryDays] = useState(30);
  const [historyRes, setHistoryRes] = useState(null);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [historyError, setHistoryError] = useState("");

  // Smart Market Comparator state
  const [compareCommodity, setCompareCommodity] = useState("Arecanut");
  const [quantityQuintals, setQuantityQuintals] = useState("5");
  const [compareEntries, setCompareEntries] = useState([]);
  const [compareResult, setCompareResult] = useState(null);
  const [comparing, setComparing] = useState(false);
  const [compareError, setCompareError] = useState("");

  const loadPrices = useCallback(
    async (refresh = false) => {
      setLoadingPrices(true);
      setPriceError("");
      try {
        const res = await fetchMarketPrices({
          commodity: commodityFilter.trim() || undefined,
          state: stateFilter || undefined,
          district: districtFilter || undefined,
          market: marketSearch.trim() || undefined,
          allow_demo: allowDemo,
          refresh,
        });
        if (
          res?.data_mode === "live_official" &&
          (!res.items || res.items.length === 0) &&
          !hasAutoBroadenedRef.current &&
          stateFilter === "Karnataka" &&
          !commodityFilter.trim() &&
          !districtFilter &&
          !marketSearch.trim() &&
          !allowDemo
        ) {
          hasAutoBroadenedRef.current = true;
          setAutoBroadenedNotice(
            "Karnataka APMCs have not published today's arrivals on Agmarknet yet; showing live official records from currently reporting states.",
          );
          setStateFilter("");
          return;
        }
        setPricesRes(res);
      } catch (err) {
        setPriceError(err?.message || "Unable to fetch market prices.");
      } finally {
        setLoadingPrices(false);
      }
    },
    [commodityFilter, stateFilter, districtFilter, marketSearch, allowDemo],
  );

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    setHistoryError("");
    try {
      const res = await fetchMarketHistory({
        commodity: historyCommodity,
        state: stateFilter || undefined,
        days: historyDays,
        allow_demo: allowDemo,
      });
      setHistoryRes(res);
    } catch (err) {
      setHistoryRes(null);
      setHistoryError(err?.message || "Unable to load historical market series.");
    } finally {
      setLoadingHistory(false);
    }
  }, [historyCommodity, stateFilter, historyDays, allowDemo]);

  useEffect(() => {
    loadPrices(false);
  }, [loadPrices]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const toggleComparatorMarket = (item) => {
    setCompareCommodity(item.commodity);
    setCompareResult(null);
    setCompareEntries((prev) => {
      const exists = prev.some((e) => e.mandi_name === item.mandi_name);
      if (exists) {
        return prev.filter((e) => e.mandi_name !== item.mandi_name);
      }
      return [
        ...prev,
        {
          mandi_name: item.mandi_name,
          district: item.district,
          state: item.state,
          distance_km: "",
          transport_cost_inr: "",
          handling_cost_inr: "",
        },
      ];
    });
  };

  const addCustomComparatorEntry = () => {
    setCompareEntries((prev) => [
      ...prev,
      {
        mandi_name: "",
        district: "",
        state: "Karnataka",
        distance_km: "",
        transport_cost_inr: "",
        handling_cost_inr: "",
      },
    ]);
  };

  const runComparison = async (e) => {
    e.preventDefault();
    setCompareError("");

    const validEntries = compareEntries.filter((x) => x.mandi_name.trim().length >= 2);
    if (validEntries.length === 0) {
      setCompareError("Select or enter at least one APMC market to compare.");
      return;
    }
    const qty = Number(quantityQuintals);
    if (!quantityQuintals || Number.isNaN(qty) || qty <= 0) {
      setCompareError("Quantity in quintals must be greater than 0.");
      return;
    }

    setComparing(true);
    try {
      const res = await compareMarkets(
        {
          commodity: compareCommodity,
          quantity_quintals: qty,
          allow_demo: allowDemo,
          entries: validEntries.map((entry) => ({
            mandi_name: entry.mandi_name.trim(),
            district: entry.district?.trim() || null,
            state: entry.state?.trim() || "Karnataka",
            distance_km:
              entry.distance_km !== "" ? Number(entry.distance_km) : null,
            transport_cost_inr:
              entry.transport_cost_inr !== ""
                ? Number(entry.transport_cost_inr)
                : null,
            handling_cost_inr:
              entry.handling_cost_inr !== ""
                ? Number(entry.handling_cost_inr)
                : null,
          })),
        },
        { language },
      );
      setCompareResult(res);
    } catch (err) {
      setCompareError(err?.message || "Failed to compare markets.");
    } finally {
      setComparing(false);
    }
  };

  const items = pricesRes?.items || [];

  return (
    <div className="space-y-6">
      {/* Data Mode & Official Notice Banner */}
      <section
        className={`flex flex-col justify-between gap-3 rounded-2xl border px-4 py-3 text-xs sm:flex-row sm:items-center ${
          pricesRes?.is_demo_data
            ? "border-amber-300 bg-amber-50 text-amber-950"
            : pricesRes?.data_mode === "unavailable"
              ? "border-slate-300 bg-white text-slate-700"
              : "border-agri-200 bg-agri-50 text-forest-950"
        }`}
      >
        <div className="flex items-start gap-2.5 sm:items-center">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 sm:mt-0" />
          <div>
            <span className="font-bold">
              {pricesRes?.is_demo_data
                ? "Demonstration Mode:"
                : pricesRes?.data_mode === "live_official"
                  ? pricesRes.cached
                    ? "Official Agmarknet Feed (Cached):"
                    : "Official Agmarknet Feed (Live Fetch):"
                  : pricesRes?.data_mode === "stored_historical"
                    ? "Stored Historical Records:"
                    : "Official Data Unavailable:"}
            </span>{" "}
            <span>
              {autoBroadenedNotice && pricesRes?.data_mode === "live_official" && items.length > 0
                ? `${autoBroadenedNotice} `
                : ""}
              {pricesRes?.notice ||
                "Checking official data.gov.in Agmarknet market availability..."}
            </span>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          {(allowDemo || pricesRes?.is_demo_data || pricesRes?.data_mode === "unavailable") && (
            <button
              type="button"
              onClick={() => setAllowDemo((prev) => !prev)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                allowDemo
                  ? "bg-amber-700 text-white hover:bg-amber-800"
                  : "bg-forest-900 text-white hover:bg-forest-800"
              }`}
            >
              {allowDemo ? "Switch to Official Only" : "Enable Demonstration Mode"}
            </button>
          )}
          <button
            type="button"
            onClick={() => loadPrices(true)}
            className="inline-flex items-center gap-1 rounded-lg border border-border-subtle bg-white px-2.5 py-1.5 text-xs font-semibold text-forest-900 hover:bg-surface-muted"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Refresh</span>
          </button>
        </div>
      </section>

      {/* Filters & Search */}
      <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="mb-4 flex flex-wrap gap-1.5">
          {PRIORITY_COMMODITIES.map((comm) => (
            <button
              key={comm || "all"}
              type="button"
              onClick={() => {
                setCommodityFilter(comm);
                if (comm) {
                  setHistoryCommodity(comm);
                  setCompareCommodity(comm);
                }
              }}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                commodityFilter === comm
                  ? "bg-forest-900 text-white"
                  : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
              }`}
            >
              {comm || "All Priority Crops"}
            </button>
          ))}
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={commodityFilter}
              onChange={(e) => setCommodityFilter(e.target.value)}
              placeholder="Search commodity..."
              className="w-full rounded-xl border border-border-subtle bg-surface-canvas py-2 pl-9 pr-3 text-xs text-slate-900 outline-none focus:border-agri-600 focus:bg-white"
            />
          </div>

          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={marketSearch}
              onChange={(e) => setMarketSearch(e.target.value)}
              placeholder="Search APMC / market..."
              className="w-full rounded-xl border border-border-subtle bg-surface-canvas py-2 pl-9 pr-3 text-xs text-slate-900 outline-none focus:border-agri-600 focus:bg-white"
            />
          </div>

          <select
            aria-label="Filter by state"
            value={stateFilter}
            onChange={(e) => {
              setAutoBroadenedNotice("");
              setStateFilter(e.target.value);
            }}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium text-slate-900 outline-none focus:border-agri-600"
          >
            <option value="">All Reporting States</option>
            <option value="Karnataka">Karnataka</option>
            <option value="Andhra Pradesh">Andhra Pradesh</option>
            <option value="Kerala">Kerala (Keralam)</option>
            <option value="Maharashtra">Maharashtra</option>
            <option value="Odisha">Odisha</option>
            <option value="Punjab">Punjab</option>
            <option value="Tamil Nadu">Tamil Nadu</option>
            <option value="Telangana">Telangana</option>
            <option value="Uttarakhand">Uttarakhand</option>
          </select>

          <select
            aria-label="Filter by district"
            value={districtFilter}
            onChange={(e) => setDistrictFilter(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-medium text-slate-900 outline-none focus:border-agri-600"
          >
            <option value="">All Districts</option>
            {KARNATAKA_DISTRICTS.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>
      </section>

      {/* Market Prices Table */}
      <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-display text-base font-bold text-forest-950">
              Market Prices &amp; Arrivals
            </h2>
            <p className="text-xs text-slate-500">
              Source: {pricesRes?.provider || "Pending"} &bull; Checked:{" "}
              {pricesRes?.fetched_at
                ? new Date(pricesRes.fetched_at).toLocaleString("en-IN")
                : "-"}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {pricesRes?.data_mode === "live_official" && (
              <StatusBadge
                label={pricesRes.cached ? "Cached Official" : "Newly Fetched"}
                tone={pricesRes.cached ? "neutral" : "info"}
              />
            )}
            <StatusBadge
              label={`${items.length} Records`}
              tone={
                pricesRes?.is_demo_data
                  ? "warning"
                  : items.length === 0
                    ? "neutral"
                    : "success"
              }
            />
          </div>
        </div>

        {loadingPrices ? (
          <div className="h-44 animate-pulse rounded-xl bg-surface-muted" />
        ) : priceError ? (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
            {priceError}
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-xl border border-border-subtle bg-surface-canvas p-8 text-center">
            <AlertCircle className="mx-auto h-8 w-8 text-slate-400" />
            <p className="mt-2 text-sm font-semibold text-forest-950">
              No Market Records Available
            </p>
            <p className="mt-1 text-xs text-slate-600">
              {pricesRes?.notice}
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
              {pricesRes?.data_mode === "live_official" && stateFilter && (
                <button
                  type="button"
                  onClick={() => {
                    setAutoBroadenedNotice("");
                    setStateFilter("");
                  }}
                  className="inline-flex items-center rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800"
                >
                  Show All Reporting States
                </button>
              )}
              {(commodityFilter || districtFilter || marketSearch) && (
                <button
                  type="button"
                  onClick={() => {
                    setAutoBroadenedNotice("");
                    setCommodityFilter("");
                    setDistrictFilter("");
                    setMarketSearch("");
                  }}
                  className="inline-flex items-center rounded-xl border border-border-subtle bg-white px-4 py-2 text-xs font-semibold text-forest-900 hover:bg-surface-muted"
                >
                  Reset Filters
                </button>
              )}
              {pricesRes?.data_mode === "unavailable" && !allowDemo && (
                <button
                  type="button"
                  onClick={() => setAllowDemo(true)}
                  className="inline-flex items-center rounded-xl bg-amber-600 px-4 py-2 text-xs font-semibold text-white hover:bg-amber-700"
                >
                  Preview Demonstration Mode
                </button>
              )}
            </div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <th className="py-2.5 pr-3">Commodity / Variety</th>
                  <th className="py-2.5 pr-3">Market / District</th>
                  <th className="py-2.5 pr-3">Min</th>
                  <th className="py-2.5 pr-3">Max</th>
                  <th className="py-2.5 pr-3">Modal</th>
                  <th className="py-2.5 pr-3">Arrivals</th>
                  <th className="py-2.5 pr-3">Date &amp; Source</th>
                  <th className="py-2.5 text-right">Compare</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {items.map((item, idx) => {
                  const selected = compareEntries.some(
                    (e) => e.mandi_name === item.mandi_name,
                  );
                  return (
                    <tr key={`${item.mandi_name}-${item.commodity}-${idx}`} className="hover:bg-surface-canvas/70">
                      <td className="py-3 pr-3">
                        <p className="font-semibold text-forest-950">
                          {item.commodity}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          {item.variety}
                          {item.grade ? ` • ${item.grade}` : ""} ({item.unit})
                        </p>
                      </td>
                      <td className="py-3 pr-3">
                        <p className="font-medium text-slate-900">
                          {item.mandi_name}
                        </p>
                        <p className="text-[11px] text-slate-500">
                          {item.district}, {item.state}
                        </p>
                      </td>
                      <td className="py-3 pr-3 font-medium text-slate-700">
                        {formatInr(Number(item.min_price_inr))}
                      </td>
                      <td className="py-3 pr-3 font-medium text-slate-700">
                        {formatInr(Number(item.max_price_inr))}
                      </td>
                      <td className="py-3 pr-3 font-display font-bold text-forest-950">
                        {formatInr(Number(item.modal_price_inr))}
                      </td>
                      <td className="py-3 pr-3 text-slate-600">
                        {item.arrival_tonnes !== null &&
                        item.arrival_tonnes !== undefined
                          ? `${Number(item.arrival_tonnes)} t`
                          : "Unavailable"}
                      </td>
                      <td className="py-3 pr-3">
                        <div className="flex flex-wrap items-center gap-1">
                          <span>{item.price_date}</span>
                          {item.is_historical && (
                            <StatusBadge label="Historical" tone="neutral" />
                          )}
                          {item.is_demo_data && (
                            <StatusBadge label="Demo" tone="warning" />
                          )}
                        </div>
                        <p className="text-[10px] text-slate-400">
                          {item.source}
                        </p>
                      </td>
                      <td className="py-3 text-right">
                        <button
                          type="button"
                          onClick={() => toggleComparatorMarket(item)}
                          className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                            selected
                              ? "bg-agri-600 text-white"
                              : "border border-border-subtle bg-white text-forest-900 hover:bg-agri-50"
                          }`}
                        >
                          {selected ? (
                            <CheckSquare className="h-3.5 w-3.5" />
                          ) : (
                            <Square className="h-3.5 w-3.5" />
                          )}
                          <span>{selected ? "Added" : "Compare"}</span>
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Bottom Grid: Historical Price Trends + Smart Market Comparator */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Historical Trends */}
        <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-display text-base font-bold text-forest-950">
                Historical Price Trends
              </h2>
              <p className="text-[11px] text-slate-500">
                Explicitly historical series (not live daily quotes)
              </p>
            </div>
            <BarChart3 className="h-4 w-4 text-agri-700" />
          </div>

          <div className="mb-4 flex gap-2">
            <select
              aria-label="History commodity"
              value={historyCommodity}
              onChange={(e) => setHistoryCommodity(e.target.value)}
              className="flex-1 rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-950"
            >
              {PRIORITY_COMMODITIES.filter(Boolean).map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <select
              aria-label="History range"
              value={historyDays}
              onChange={(e) => setHistoryDays(Number(e.target.value))}
              className="rounded-xl border border-border-subtle bg-surface-canvas px-2.5 py-1.5 text-xs font-semibold text-forest-950"
            >
              <option value={14}>14 Days</option>
              <option value={30}>30 Days</option>
              <option value={90}>90 Days</option>
            </select>
          </div>

          {loadingHistory ? (
            <div className="h-52 animate-pulse rounded-xl bg-surface-muted" />
          ) : historyError ? (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-center text-xs text-rose-800">
              {historyError}
            </div>
          ) : !historyRes?.series?.length ? (
            <div className="rounded-xl bg-surface-canvas p-6 text-center text-xs text-slate-500">
              {historyRes?.notice ||
                "No historical trend records available for this commodity."}
            </div>
          ) : (
            <>
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={historyRes.series.map((p) => ({
                      date: p.price_date,
                      modal: Number(p.modal_price_inr),
                      min: Number(p.min_price_inr),
                      max: Number(p.max_price_inr),
                    }))}
                    margin={{ top: 6, right: 8, left: -8, bottom: 0 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                    <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                    <YAxis tick={{ fontSize: 10 }} />
                    <Tooltip formatter={(v) => formatInr(v)} />
                    <Line
                      type="monotone"
                      dataKey="modal"
                      name="Modal Price"
                      stroke="#15803d"
                      strokeWidth={2.5}
                      dot={{ r: 3 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="min"
                      name="Min Price"
                      stroke="#64748b"
                      strokeDasharray="4 4"
                      strokeWidth={1.5}
                    />
                    <Line
                      type="monotone"
                      dataKey="max"
                      name="Max Price"
                      stroke="#d97706"
                      strokeDasharray="4 4"
                      strokeWidth={1.5}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <p className="mt-2 text-[11px] text-slate-500">
                {historyRes.notice}
              </p>
            </>
          )}
        </section>

        {/* Smart Market Comparator */}
        <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-7">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
            <div>
              <h2 className="font-display text-base font-bold text-forest-950">
                Smart Market Comparator
              </h2>
              <p className="text-xs text-slate-500">
                Compare modal price, distance, transport cost, and estimated net
                return
              </p>
            </div>
            <button
              type="button"
              onClick={addCustomComparatorEntry}
              className="inline-flex items-center gap-1 rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-900 hover:bg-surface-muted"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>Add Market Row</span>
            </button>
          </div>

          <form onSubmit={runComparison} className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Commodity
                </label>
                <input
                  type="text"
                  value={compareCommodity}
                  onChange={(e) => setCompareCommodity(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-1.5 text-xs outline-none focus:border-agri-600"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Harvest Quantity (Quintals)
                </label>
                <input
                  type="number"
                  step="0.1"
                  min="0.1"
                  value={quantityQuintals}
                  onChange={(e) => setQuantityQuintals(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-border-subtle px-3 py-1.5 text-xs outline-none focus:border-agri-600"
                />
              </div>
            </div>

            {compareEntries.length === 0 ? (
              <div className="rounded-xl border border-dashed border-border-subtle bg-surface-canvas p-4 text-center text-xs text-slate-500">
                Click &ldquo;Compare&rdquo; on markets in the table above or
                click &ldquo;Add Market Row&rdquo;.
              </div>
            ) : (
              <div className="space-y-2.5">
                {compareEntries.map((entry, idx) => (
                  <div
                    key={idx}
                    className="grid items-end gap-2 rounded-xl border border-border-subtle bg-surface-canvas p-3 sm:grid-cols-12"
                  >
                    <div className="sm:col-span-4">
                      <label className="block text-[10px] font-semibold text-slate-500">
                        APMC Market *
                      </label>
                      <input
                        type="text"
                        value={entry.mandi_name}
                        onChange={(e) =>
                          setCompareEntries((prev) =>
                            prev.map((row, i) =>
                              i === idx
                                ? { ...row, mandi_name: e.target.value }
                                : row,
                            ),
                          )
                        }
                        placeholder="e.g., Shivamogga APMC"
                        className="mt-0.5 w-full rounded-lg border border-border-subtle bg-white px-2.5 py-1.5 text-xs"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className="block text-[10px] font-semibold text-slate-500">
                        Distance (km)
                      </label>
                      <input
                        type="number"
                        min="0"
                        value={entry.distance_km}
                        onChange={(e) =>
                          setCompareEntries((prev) =>
                            prev.map((row, i) =>
                              i === idx
                                ? { ...row, distance_km: e.target.value }
                                : row,
                            ),
                          )
                        }
                        placeholder="km"
                        className="mt-0.5 w-full rounded-lg border border-border-subtle bg-white px-2 py-1.5 text-xs"
                      />
                    </div>
                    <div className="sm:col-span-3">
                      <label className="block text-[10px] font-semibold text-slate-500">
                        Transport Cost (₹)
                      </label>
                      <input
                        type="number"
                        min="0"
                        value={entry.transport_cost_inr}
                        onChange={(e) =>
                          setCompareEntries((prev) =>
                            prev.map((row, i) =>
                              i === idx
                                ? { ...row, transport_cost_inr: e.target.value }
                                : row,
                            ),
                          )
                        }
                        placeholder="Optional"
                        className="mt-0.5 w-full rounded-lg border border-border-subtle bg-white px-2 py-1.5 text-xs"
                      />
                    </div>
                    <div className="sm:col-span-2">
                      <label className="block text-[10px] font-semibold text-slate-500">
                        Handling (₹)
                      </label>
                      <input
                        type="number"
                        min="0"
                        value={entry.handling_cost_inr}
                        onChange={(e) =>
                          setCompareEntries((prev) =>
                            prev.map((row, i) =>
                              i === idx
                                ? { ...row, handling_cost_inr: e.target.value }
                                : row,
                            ),
                          )
                        }
                        placeholder="0"
                        className="mt-0.5 w-full rounded-lg border border-border-subtle bg-white px-2 py-1.5 text-xs"
                      />
                    </div>
                    <div className="sm:col-span-1 flex justify-end">
                      <button
                        type="button"
                        onClick={() =>
                          setCompareEntries((prev) =>
                            prev.filter((_, i) => i !== idx),
                          )
                        }
                        className="rounded-lg p-1.5 text-rose-600 hover:bg-rose-50"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {compareError && (
              <p className="text-xs text-rose-600">{compareError}</p>
            )}

            <button
              type="submit"
              disabled={comparing || compareEntries.length === 0}
              className="inline-flex items-center gap-2 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-50"
            >
              {comparing ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Scale className="h-3.5 w-3.5" />
              )}
              <span>Compare Net Returns</span>
            </button>
          </form>

          {compareResult && (
            <div className="mt-5 space-y-3 border-t border-border-subtle pt-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
                <span className="flex-1">{compareResult.comparison_guidance}</span>
                <SpeakButton
                  compact
                  language={language}
                  text={compareResult.comparison_guidance}
                />
              </div>

              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
                  <thead>
                    <tr className="text-[11px] font-bold uppercase text-slate-500">
                      <th className="py-2 pr-3">Market</th>
                      <th className="py-2 pr-3">Modal Price</th>
                      <th className="py-2 pr-3">Gross Est.</th>
                      <th className="py-2 pr-3">Transport</th>
                      <th className="py-2 pr-3">Est. Net Return</th>
                      <th className="py-2">Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border-subtle">
                    {compareResult.rows.map((row, idx) => (
                      <tr key={`${row.mandi_name}-${idx}`}>
                        <td className="py-2.5 pr-3 font-semibold text-forest-950">
                          {row.mandi_name}
                          {row.distance_km !== null &&
                            row.distance_km !== undefined && (
                              <span className="block text-[11px] font-normal text-slate-500">
                                {row.distance_km} km
                              </span>
                            )}
                        </td>
                        <td className="py-2.5 pr-3">
                          {row.price_available
                            ? `${formatInr(Number(row.modal_price_inr))}/${row.unit}`
                            : "Unavailable"}
                        </td>
                        <td className="py-2.5 pr-3">
                          {row.gross_revenue_inr !== null
                            ? formatInr(Number(row.gross_revenue_inr))
                            : "-"}
                        </td>
                        <td className="py-2.5 pr-3">
                          {row.transport_cost_inr !== null
                            ? formatInr(Number(row.transport_cost_inr))
                            : "Not entered"}
                        </td>
                        <td className="py-2.5 pr-3 font-display font-bold text-agri-700">
                          {row.estimated_net_return_inr !== null
                            ? formatInr(Number(row.estimated_net_return_inr))
                            : "Pending transport"}
                        </td>
                        <td className="py-2.5 text-[11px] text-slate-600">
                          {row.notes}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
