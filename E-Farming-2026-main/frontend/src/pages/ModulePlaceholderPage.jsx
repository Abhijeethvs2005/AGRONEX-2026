import { ArrowLeft, Construction, Layers } from "lucide-react";
import { Link } from "react-router-dom";

export function ModulePlaceholderPage({
  title,
  description,
  phase = "Scheduled in Next Implementation",
  plannedHighlights = [],
}) {
  return (
    <div className="mx-auto max-w-3xl py-6">
      <div className="rounded-2xl border border-border-subtle bg-white p-6 shadow-[var(--shadow-card)] sm:p-8">
        <div className="inline-flex items-center gap-2 rounded-full bg-agri-50 px-3 py-1 text-xs font-semibold text-agri-700 ring-1 ring-agri-200">
          <Construction className="h-3.5 w-3.5" />
          <span>{phase}</span>
        </div>

        <h2 className="mt-4 font-display text-2xl font-bold text-forest-950">
          {title}
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">
          {description}
        </p>

        {plannedHighlights.length > 0 && (
          <div className="mt-6 rounded-xl border border-border-subtle bg-surface-canvas p-4">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-forest-800">
              <Layers className="h-3.5 w-3.5 text-agri-600" />
              <span>Planned Module Scope</span>
            </div>
            <ul className="mt-3 space-y-2 text-sm text-slate-700">
              {plannedHighlights.map((item) => (
                <li key={item} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-agri-600" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-2 rounded-lg bg-forest-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-forest-800"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to Dashboard</span>
          </Link>
          <Link
            to="/"
            className="inline-flex items-center rounded-lg border border-border-subtle bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-surface-muted"
          >
            Landing Page
          </Link>
        </div>
      </div>
    </div>
  );
}
