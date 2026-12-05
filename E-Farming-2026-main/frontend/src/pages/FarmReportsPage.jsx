import {
  AlertCircle,
  Download,
  FileSpreadsheet,
  FileText,
  Info,
  Loader2,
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
  downloadFarmReportCsv,
  downloadFarmReportPdf,
  generateFarmReport,
} from "../services/reportService";
import { formatInr } from "../utils/formatters";

const REPORT_TYPES = [
  { value: "overall_financial", label: "Overall Financial Report" },
  { value: "income_expense", label: "Income & Expense Report" },
  { value: "monthly_pnl", label: "Monthly Profit & Loss Report" },
  { value: "crop_profitability", label: "Crop-Wise Profitability Report" },
  { value: "expense_category", label: "Expense Category Report" },
  { value: "crop_sales", label: "Crop Sales Report" },
  { value: "harvest_income", label: "Harvest Income Report" },
];

const SEASONS = ["Kharif", "Rabi", "Summer", "Perennial", "Whole Year"];

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

export function FarmReportsPage() {
  const [farms, setFarms] = useState([]);
  const [crops, setCrops] = useState([]);

  const [reportType, setReportType] = useState("overall_financial");
  const [farmId, setFarmId] = useState("");
  const [cropId, setCropId] = useState("");
  const [season, setSeason] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState("");
  const [error, setError] = useState("");

  const buildParams = useCallback(
    () => ({
      report_type: reportType,
      farm_id: farmId || undefined,
      crop_id: cropId || undefined,
      season: season || undefined,
      from_date: fromDate || undefined,
      to_date: toDate || undefined,
    }),
    [reportType, farmId, cropId, season, fromDate, toDate],
  );

  const loadReport = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [farmsRes, cropsRes, repRes] = await Promise.all([
        listFarms(),
        listCrops(),
        generateFarmReport(buildParams()),
      ]);
      setFarms(farmsRes.items || []);
      setCrops(cropsRes.items || []);
      setReport(repRes);
    } catch (err) {
      setError(err?.message || "Failed to generate farm report.");
    } finally {
      setLoading(false);
    }
  }, [buildParams]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const handleExport = async (format) => {
    setExporting(format);
    setError("");
    try {
      const params = buildParams();
      if (format === "csv") {
        const blob = await downloadFarmReportCsv(params);
        triggerBlobDownload(blob, `agronex_${reportType}_report.csv`);
      } else {
        const blob = await downloadFarmReportPdf(params);
        triggerBlobDownload(blob, `agronex_${reportType}_report.pdf`);
      }
    } catch (err) {
      setError(err?.message || `Failed to export ${format.toUpperCase()} report.`);
    } finally {
      setExporting("");
    }
  };

  return (
    <div className="space-y-6">
      {/* Report Controls & Exports */}
      <section className="space-y-4 rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-display text-base font-bold text-forest-950">
              Agricultural Financial &amp; Crop Reports
            </h2>
            <p className="text-xs text-slate-500">
              Generated directly from your live database records using identical Farm Finance calculations.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={loading || Boolean(exporting)}
              onClick={() => handleExport("csv")}
              className="inline-flex items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3.5 py-2 text-xs font-semibold text-forest-950 hover:bg-surface-muted disabled:opacity-50"
            >
              {exporting === "csv" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
              <span>Export CSV</span>
            </button>
            <button
              type="button"
              disabled={loading || Boolean(exporting)}
              onClick={() => handleExport("pdf")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-forest-900 px-4 py-2 text-xs font-semibold text-white hover:bg-forest-800 disabled:opacity-50"
            >
              {exporting === "pdf" ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <FileText className="h-3.5 w-3.5" />}
              <span>Download PDF</span>
            </button>
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <select
            aria-label="Select report type"
            value={reportType}
            onChange={(e) => setReportType(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs font-semibold text-forest-950 lg:col-span-2"
          >
            {REPORT_TYPES.map((r) => (
              <option key={r.value} value={r.value}>{r.label}</option>
            ))}
          </select>

          <select
            aria-label="Filter by farm"
            value={farmId}
            onChange={(e) => setFarmId(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
          >
            <option value="">All Farms</option>
            {farms.map((f) => (
              <option key={f.id} value={f.id}>{f.name}</option>
            ))}
          </select>

          <select
            aria-label="Filter by crop"
            value={cropId}
            onChange={(e) => setCropId(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
          >
            <option value="">All Crops</option>
            {crops.map((c) => (
              <option key={c.id} value={c.id}>{c.crop_name}</option>
            ))}
          </select>

          <select
            aria-label="Filter by season"
            value={season}
            onChange={(e) => setSeason(e.target.value)}
            className="rounded-xl border border-border-subtle bg-surface-canvas px-3 py-2 text-xs"
          >
            <option value="">All Seasons</option>
            {SEASONS.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>

          <div className="flex gap-2">
            <input
              type="date"
              aria-label="From date"
              value={fromDate}
              onChange={(e) => setFromDate(e.target.value)}
              className="w-full rounded-xl border border-border-subtle bg-surface-canvas px-2 py-2 text-xs"
            />
            <input
              type="date"
              aria-label="To date"
              value={toDate}
              onChange={(e) => setToDate(e.target.value)}
              className="w-full rounded-xl border border-border-subtle bg-surface-canvas px-2 py-2 text-xs"
            />
          </div>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800">
          <AlertCircle className="h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="h-72 animate-pulse rounded-2xl bg-surface-muted" />
      ) : report ? (
        <>
          {/* Report Metadata Banner */}
          <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
              <div>
                <h3 className="font-display text-lg font-bold text-forest-950">{report.report_title}</h3>
                <p className="text-xs text-slate-500">
                  Selected Date Range: <strong>{report.date_range_label}</strong> &bull; Generated:{" "}
                  {new Date(report.generated_at).toLocaleString("en-IN")}
                </p>
              </div>
              <StatusBadge
                label={report.summary.profit_status}
                tone={
                  report.summary.profit_status === "profit"
                    ? "success"
                    : report.summary.profit_status === "loss"
                      ? "error"
                      : "neutral"
                }
              />
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5 text-xs">
              <div className="rounded-xl bg-surface-canvas p-3">
                <p className="text-slate-500">Total Income</p>
                <p className="mt-1 font-display text-lg font-bold text-agri-700">
                  {formatInr(Number(report.summary.total_income_inr))}
                </p>
              </div>
              <div className="rounded-xl bg-surface-canvas p-3">
                <p className="text-slate-500">Cash Received</p>
                <p className="mt-1 font-display text-lg font-bold text-forest-950">
                  {formatInr(Number(report.summary.received_income_inr))}
                </p>
              </div>
              <div className="rounded-xl bg-surface-canvas p-3">
                <p className="text-slate-500">Pending Receivables</p>
                <p className="mt-1 font-display text-lg font-bold text-amber-700">
                  {formatInr(Number(report.summary.pending_receivables_inr))}
                </p>
              </div>
              <div className="rounded-xl bg-surface-canvas p-3">
                <p className="text-slate-500">Total Expenses</p>
                <p className="mt-1 font-display text-lg font-bold text-rose-700">
                  {formatInr(Number(report.summary.total_expenses_inr))}
                </p>
              </div>
              <div className="rounded-xl bg-surface-canvas p-3">
                <p className="text-slate-500">Net Profit / Loss</p>
                <p className="mt-1 font-display text-lg font-bold text-forest-950">
                  {formatInr(Number(report.summary.net_profit_loss_inr))}
                </p>
              </div>
            </div>

            <div className="mt-3 flex items-start gap-2 rounded-xl border border-sky-200 bg-sky-50/70 px-3.5 py-2.5 text-xs text-sky-950">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" />
              <span>{report.calculation_summary}</span>
            </div>
          </section>

          {!report.has_data ? (
            <section className="rounded-2xl border border-dashed border-border-subtle bg-white p-10 text-center">
              <FileSpreadsheet className="mx-auto h-8 w-8 text-slate-400" />
              <p className="mt-3 text-sm font-semibold text-forest-950">No Report Records Found</p>
              <p className="mt-1 text-xs text-slate-500">{report.empty_message}</p>
            </section>
          ) : (
            <>
              {/* Report Chart */}
              {(report.monthly_series?.length > 0 || report.category_breakdown?.length > 0) && (
                <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
                  <h4 className="mb-3 font-display text-sm font-bold text-forest-950">
                    {reportType === "expense_category"
                      ? "Category Distribution"
                      : reportType === "crop_profitability"
                        ? "Crop-Wise Income vs Expenses"
                        : "Monthly Financial Performance"}
                  </h4>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      {reportType === "expense_category" ? (
                        <BarChart
                          data={report.category_breakdown.map((c) => ({
                            name: c.label,
                            amount: Number(c.amount_inr),
                          }))}
                        >
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                          <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                          <YAxis tick={{ fontSize: 11 }} />
                          <Tooltip formatter={(v) => formatInr(v)} />
                          <Bar dataKey="amount" name="Expense" fill="#174431" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      ) : reportType === "crop_profitability" ? (
                        <BarChart
                          data={report.crop_profitability.map((c) => ({
                            crop: c.crop_name,
                            income: Number(c.total_income_inr),
                            expenses: Number(c.total_expenses_inr),
                          }))}
                        >
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                          <XAxis dataKey="crop" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} />
                          <Tooltip formatter={(v) => formatInr(v)} />
                          <Legend />
                          <Bar dataKey="income" name="Income" fill="#16a34a" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="expenses" name="Expenses" fill="#dc2626" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      ) : (
                        <BarChart
                          data={report.monthly_series.map((m) => ({
                            month: m.month,
                            income: Number(m.income_inr),
                            expenses: Number(m.expenses_inr),
                            net: Number(m.net_inr),
                          }))}
                        >
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8e4" />
                          <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} />
                          <Tooltip formatter={(v) => formatInr(v)} />
                          <Legend />
                          <Bar dataKey="income" name="Income" fill="#16a34a" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="expenses" name="Expenses" fill="#dc2626" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      )}
                    </ResponsiveContainer>
                  </div>
                </section>
              )}

              {/* Detailed Table */}
              <section className="rounded-2xl border border-border-subtle bg-white p-5 shadow-[var(--shadow-card)]">
                <h4 className="mb-3 font-display text-sm font-bold text-forest-950">
                  Detailed Records ({report.rows.length})
                </h4>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-border-subtle text-left text-xs">
                    <thead>
                      <tr className="text-[11px] font-bold uppercase text-slate-500">
                        {report.columns.map((col) => (
                          <th key={col} className="py-2 pr-3">{col}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border-subtle">
                      {report.rows.map((row, rIdx) => (
                        <tr key={rIdx}>
                          {report.columns.map((col) => (
                            <td key={col} className="py-2 pr-3 text-slate-700">
                              {row[col]}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
        </>
      ) : null}
    </div>
  );
}
