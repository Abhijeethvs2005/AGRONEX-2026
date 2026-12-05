import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  CloudRain,
  CloudSun,
  Compass,
  Droplets,
  Info,
  MapPin,
  RefreshCw,
  Search,
  Thermometer,
  Wind,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { SpeakButton } from "../components/SpeakButton";
import { StatusBadge } from "../components/StatusBadge";
import { KARNATAKA_DISTRICTS } from "../config/karnatakaOptions";
import { useLanguage } from "../context/LanguageContext";
import { listFarms } from "../services/farmService";
import {
  fetchCurrentWeather,
  fetchWeatherForecast,
} from "../services/weatherService";

export function WeatherPage() {
  const { language } = useLanguage();
  const [farms, setFarms] = useState([]);
  const [mode, setMode] = useState("district"); // "farm" | "district" | "custom"
  const [selectedFarmId, setSelectedFarmId] = useState("");
  const [selectedDistrict, setSelectedDistrict] = useState("Mandya");
  const [customQuery, setCustomQuery] = useState("");

  const [current, setCurrent] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    listFarms()
      .then((res) => {
        const items = res.items || [];
        setFarms(items);
        if (items.length > 0) {
          setSelectedFarmId(items[0].id);
          setMode("farm");
        }
      })
      .catch(() => {
        setFarms([]);
      });
  }, []);

  const buildParams = useCallback(
    (forceRefresh = false) => {
      const base = { refresh: forceRefresh };
      if (mode === "farm" && selectedFarmId) {
        return { ...base, farm_id: selectedFarmId };
      }
      if (mode === "custom" && customQuery.trim().length >= 2) {
        return { ...base, location: customQuery.trim() };
      }
      return { ...base, district: selectedDistrict };
    },
    [mode, selectedFarmId, selectedDistrict, customQuery],
  );

  const loadWeather = useCallback(
    async (forceRefresh = false) => {
      if (forceRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }
      setError("");

      try {
        const params = buildParams(forceRefresh);
        const [curRes, fcRes] = await Promise.all([
          fetchCurrentWeather(params),
          fetchWeatherForecast({ ...params, days: 7, language }),
        ]);
        setCurrent(curRes);
        setForecast(fcRes);
      } catch (err) {
        setError(err?.message || "Unable to fetch live weather data.");
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [buildParams, language],
  );

  useEffect(() => {
    if (mode !== "custom") {
      loadWeather(false);
    }
  }, [mode, selectedFarmId, selectedDistrict, loadWeather]);

  const handleCustomSearch = (e) => {
    e.preventDefault();
    if (customQuery.trim().length >= 2) {
      loadWeather(false);
    }
  };

  const chartData = (forecast?.days || []).map((d) => ({
    date: new Date(`${d.forecast_date}T00:00:00`).toLocaleDateString("en-IN", {
      weekday: "short",
      day: "numeric",
    }),
    tempMax: d.temp_max_c,
    tempMin: d.temp_min_c,
    rainMm: d.precipitation_mm ?? 0,
  }));

  return (
    <div className="space-y-6">
      {/* Location Selector & Refresh Bar */}
      <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2">
            {farms.length > 0 && (
              <button
                type="button"
                onClick={() => setMode("farm")}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  mode === "farm"
                    ? "bg-forest-900 text-white"
                    : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
                }`}
              >
                My Farm
              </button>
            )}
            <button
              type="button"
              onClick={() => setMode("district")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                mode === "district"
                  ? "bg-forest-900 text-white"
                  : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
              }`}
            >
              Karnataka District
            </button>
            <button
              type="button"
              onClick={() => setMode("custom")}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                mode === "custom"
                  ? "bg-forest-900 text-white"
                  : "bg-surface-canvas text-slate-700 hover:bg-surface-muted"
              }`}
            >
              Search Location
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {mode === "farm" && farms.length > 0 && (
              <select
                aria-label="Select farm for weather"
                value={selectedFarmId}
                onChange={(e) => setSelectedFarmId(e.target.value)}
                className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-950 outline-none"
              >
                {farms.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name} ({f.district})
                  </option>
                ))}
              </select>
            )}

            {mode === "district" && (
              <select
                aria-label="Select Karnataka district"
                value={selectedDistrict}
                onChange={(e) => setSelectedDistrict(e.target.value)}
                className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs font-semibold text-forest-950 outline-none"
              >
                {KARNATAKA_DISTRICTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            )}

            {mode === "custom" && (
              <form onSubmit={handleCustomSearch} className="flex items-center gap-1.5">
                <input
                  type="text"
                  value={customQuery}
                  onChange={(e) => setCustomQuery(e.target.value)}
                  placeholder="e.g., Thirthahalli, Karnataka"
                  className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-1.5 text-xs text-slate-900 outline-none focus:border-agri-600"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1 rounded-xl bg-forest-900 px-3 py-1.5 text-xs font-semibold text-white"
                >
                  <Search className="h-3.5 w-3.5" />
                  <span>Lookup</span>
                </button>
              </form>
            )}

            <button
              type="button"
              disabled={refreshing || loading}
              onClick={() => loadWeather(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3 py-1.5 text-xs font-semibold text-forest-900 hover:bg-agri-50 disabled:opacity-50"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
              />
              <span>Refresh</span>
            </button>
          </div>
        </div>

        {/* Provenance & Timestamps */}
        {current && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle pt-3 text-xs text-slate-600">
            <span className="inline-flex items-center gap-1.5 font-medium text-forest-950">
              <MapPin className="h-3.5 w-3.5 text-agri-600" />
              <span>{current.location.label}</span>
              <span className="text-slate-400">
                ({current.location.latitude.toFixed(3)},{" "}
                {current.location.longitude.toFixed(3)})
              </span>
            </span>

            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge
                label={current.cached ? "Cached" : "Live Fetch"}
                tone={current.cached ? "neutral" : "success"}
              />
              <span>
                Provider:{" "}
                <a
                  href={current.provider_url}
                  target="_blank"
                  rel="noreferrer"
                  className="font-semibold text-agri-700 hover:underline"
                >
                  {current.provider}
                </a>
              </span>
              <span>
                &bull; Observed:{" "}
                {new Date(current.observed_at).toLocaleString("en-IN")}
              </span>
            </div>
          </div>
        )}
      </section>

      {loading && (
        <div className="space-y-4 animate-pulse">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="h-28 rounded-2xl bg-surface-muted" />
            ))}
          </div>
          <div className="h-72 rounded-2xl bg-surface-muted" />
        </div>
      )}

      {!loading && error && (
        <div className="rounded-2xl border border-rose-200 bg-white p-8 text-center shadow-[var(--shadow-card)]">
          <AlertCircle className="mx-auto h-9 w-9 text-rose-600" />
          <h2 className="mt-2 font-display text-base font-bold text-slate-900">
            Weather Data Unavailable
          </h2>
          <p className="mt-1 text-xs text-slate-600">{error}</p>
          <button
            type="button"
            onClick={() => loadWeather(true)}
            className="mt-4 inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Retry</span>
          </button>
        </div>
      )}

      {!loading && !error && current && forecast && (
        <>
          {/* Current Weather Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Temperature</span>
                <Thermometer className="h-4 w-4 text-amber-600" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {current.temperature_c !== null ? `${current.temperature_c}°C` : "N/A"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {current.condition}
                {current.apparent_temperature_c !== null
                  ? ` • Feels like ${current.apparent_temperature_c}°C`
                  : ""}
              </p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Relative Humidity</span>
                <Droplets className="h-4 w-4 text-sky-600" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {current.humidity_pct !== null ? `${current.humidity_pct}%` : "N/A"}
              </p>
              <p className="mt-1 text-xs text-slate-500">Near-surface estimate</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Current Rainfall</span>
                <CloudRain className="h-4 w-4 text-agri-700" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {current.rainfall_mm !== null ? `${current.rainfall_mm} mm` : "N/A"}
              </p>
              <p className="mt-1 text-xs text-slate-500">Current interval</p>
            </div>

            <div className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
                <span>Wind</span>
                <Wind className="h-4 w-4 text-forest-700" />
              </div>
              <p className="mt-2 font-display text-2xl font-extrabold text-forest-950">
                {current.wind_speed_kph !== null
                  ? `${current.wind_speed_kph} km/h`
                  : "N/A"}
              </p>
              <p className="mt-1 inline-flex items-center gap-1 text-xs text-slate-500">
                <Compass className="h-3 w-3" />
                {current.wind_direction_deg !== null
                  ? `Direction ${current.wind_direction_deg}°`
                  : "Direction N/A"}
              </p>
            </div>
          </div>

          {/* Observation vs Forecast Distinction */}
          <div className="flex items-start gap-2.5 rounded-2xl border border-sky-200 bg-sky-50/70 px-4 py-3 text-xs text-sky-950">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
            <div>
              <p>{current.observation_note}</p>
              <p className="mt-1 font-medium">{forecast.uncertainty_notice}</p>
            </div>
          </div>

          {/* Alerts & Weather-to-Action Grid */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display text-base font-bold text-forest-950">
                  Weather Alerts
                </h2>
                <StatusBadge
                  label={`${forecast.alerts.length} Active`}
                  tone={forecast.alerts.length > 0 ? "warning" : "success"}
                />
              </div>

              {forecast.alerts.length === 0 ? (
                <div className="rounded-xl bg-agri-50 p-4 text-xs text-forest-900">
                  <p className="inline-flex items-center gap-1.5 font-semibold">
                    <CheckCircle2 className="h-4 w-4 text-agri-700" />
                    <span>No severe threshold alerts triggered in the 7-day window.</span>
                  </p>
                </div>
              ) : (
                <div className="space-y-2.5">
                  {forecast.alerts.map((alert, idx) => (
                    <div
                      key={`${alert.code}-${idx}`}
                      className="rounded-xl border border-border-subtle bg-surface-canvas p-3"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="inline-flex items-center gap-1.5 text-xs font-bold text-forest-950">
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                          {alert.title}
                        </span>
                        <StatusBadge
                          label={alert.severity}
                          tone={
                            alert.severity === "severe"
                              ? "error"
                              : alert.severity === "warning"
                                ? "warning"
                                : "neutral"
                          }
                        />
                      </div>
                      <p className="mt-1 text-xs text-slate-600">
                        {alert.description}
                      </p>
                    </div>
                  ))}
                </div>
              )}

              <p className="mt-3 text-[11px] text-slate-500">
                {forecast.alert_source_note}
              </p>
            </section>

            <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)] lg:col-span-7">
              <div className="mb-3 flex items-center justify-between">
                <div>
                  <h2 className="font-display text-base font-bold text-forest-950">
                    Weather-to-Action Engine
                  </h2>
                  <p className="text-xs text-slate-500">
                    Suggestions tailored to your location, registered crops, and
                    7-day forecast
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {forecast.farming_actions?.length > 0 && (
                    <SpeakButton
                      compact
                      language={language}
                      text={forecast.farming_actions
                        .map((a) => `${a.title}. ${a.rationale}`)
                        .join(" ")}
                    />
                  )}
                  <CloudSun className="h-5 w-5 text-agri-600" />
                </div>
              </div>

              <div className="space-y-3">
                {forecast.farming_actions.map((action, idx) => (
                  <div
                    key={`${action.category}-${idx}`}
                    className="rounded-xl border border-border-subtle bg-surface-canvas p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-forest-950">
                        {action.title}
                      </p>
                      <StatusBadge
                        label={`${action.priority} priority`}
                        tone={
                          action.priority === "high"
                            ? "warning"
                            : action.priority === "medium"
                              ? "neutral"
                              : "success"
                        }
                      />
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                      {action.rationale}
                    </p>
                    <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
                      <span>Source: {action.guideline_reference}</span>
                      {action.affected_crops.length > 0 && (
                        <span>
                          &bull; Crops: {action.affected_crops.join(", ")}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>

          {/* 7-Day Forecast Cards + Chart */}
          <section className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)]">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-display text-base font-bold text-forest-950">
                  7-Day Weather Forecast
                </h2>
                <p className="text-xs text-slate-500">
                  Forecast fetched at{" "}
                  {new Date(forecast.fetched_at).toLocaleString("en-IN")}
                </p>
              </div>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-7">
              {forecast.days.map((day) => (
                <div
                  key={day.forecast_date}
                  className="rounded-xl border border-border-subtle bg-surface-canvas p-3 text-xs"
                >
                  <p className="font-bold text-forest-950">
                    {new Date(`${day.forecast_date}T00:00:00`).toLocaleDateString(
                      "en-IN",
                      { weekday: "short", day: "numeric", month: "short" },
                    )}
                  </p>
                  <p className="mt-1 truncate text-[11px] text-slate-500">
                    {day.condition}
                  </p>
                  <p className="mt-2 font-display text-sm font-bold text-forest-950">
                    {day.temp_max_c ?? "-"}&deg; / {day.temp_min_c ?? "-"}&deg;C
                  </p>
                  <p className="mt-1 text-[11px] text-sky-700">
                    Rain: {day.precipitation_mm ?? 0} mm
                    {day.precipitation_probability_pct !== null
                      ? ` (${day.precipitation_probability_pct}%)`
                      : ""}
                  </p>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    Wind: {day.wind_speed_max_kph ?? "-"} km/h
                  </p>
                </div>
              ))}
            </div>

            <div className="mt-6 h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart
                  data={chartData}
                  margin={{ top: 10, right: 10, left: -15, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis yAxisId="temp" tick={{ fontSize: 11 }} unit="°C" />
                  <YAxis
                    yAxisId="rain"
                    orientation="right"
                    tick={{ fontSize: 11 }}
                    unit="mm"
                  />
                  <Tooltip />
                  <Bar
                    yAxisId="rain"
                    dataKey="rainMm"
                    name="Rainfall (mm)"
                    fill="#38bdf8"
                    radius={[4, 4, 0, 0]}
                  />
                  <Line
                    yAxisId="temp"
                    type="monotone"
                    dataKey="tempMax"
                    name="Max Temp (°C)"
                    stroke="#d97706"
                    strokeWidth={2}
                  />
                  <Line
                    yAxisId="temp"
                    type="monotone"
                    dataKey="tempMin"
                    name="Min Temp (°C)"
                    stroke="#15803d"
                    strokeWidth={2}
                  />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
