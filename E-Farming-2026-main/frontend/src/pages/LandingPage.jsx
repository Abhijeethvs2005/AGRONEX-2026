import { motion } from "framer-motion";
import {
  ArrowRight,
  Bot,
  CalendarDays,
  CheckCircle2,
  CloudSun,
  MapPin,
  Microscope,
  ShieldCheck,
  Sprout,
  Stethoscope,
  TrendingUp,
  Wallet,
} from "lucide-react";
import { Link } from "react-router-dom";
import { RevealSection, TiltCard } from "../components/motion/MotionPrimitives";
import { StatusBadge } from "../components/StatusBadge";
import { useApiHealth } from "../hooks/useApiHealth";

const CAPABILITIES = [
  {
    icon: Microscope,
    title: "AI Crop Doctor (Multimodal Vision)",
    description:
      "Inspect actual leaf photos for spots, blights, pests, or nutrient stress with clear uncertainty warnings and safety-first guidance.",
  },
  {
    icon: CloudSun,
    title: "Taluk Weather Intelligence",
    description:
      "Karnataka taluk-level live conditions, 7-day Open-Meteo forecasts, and actionable spray or irrigation alerts.",
  },
  {
    icon: TrendingUp,
    title: "Official APMC Mandi Prices",
    description:
      "Compare modal commodity prices across Karnataka mandis and track multi-week harvest price trends.",
  },
  {
    icon: Wallet,
    title: "Farm Finance & PDF Reports",
    description:
      "Track categorized expenses, crop sales, pending receivables, separate credit loans, and downloadable PDF/CSV reports.",
  },
  {
    icon: Stethoscope,
    title: "Expert Connect",
    description:
      "Consult verified agricultural specialists across plant protection, soil health, horticulture, and irrigation.",
  },
  {
    icon: CalendarDays,
    title: "Crop Planner, Assistant & Schemes",
    description:
      "Plan seasonal crop tasks, ask voice-enabled questions in 12 Indian languages, and check Karnataka & Central schemes.",
  },
];

export function LandingPage() {
  const { data: health, loading: healthLoading, error: healthError } = useApiHealth();

  return (
    <div>
      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-forest-950 via-forest-900 to-forest-800 text-white">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:px-8 lg:py-24">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35 }}
            className="lg:col-span-7"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-agri-400/30 bg-white/10 px-3.5 py-1 text-xs font-semibold text-agri-200">
              <MapPin className="h-3.5 w-3.5 text-agri-400" />
              <span>Built for Small &amp; Marginal Farmers in Karnataka</span>
            </div>

            <h1 className="mt-5 font-display text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
              Smart Farming Intelligence for{" "}
              <span className="text-agri-400">Every Acre.</span>
            </h1>

            <p className="mt-5 max-w-2xl text-base leading-relaxed text-emerald-100/85 sm:text-lg">
              AGRONEX brings together verified agronomy advisory, taluk-level
              weather forecasts, APMC mandi price tracking, and farm finance
              clarity in one calm, mobile-friendly workspace.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-agri-500 px-5 py-3 text-sm font-bold text-forest-950 shadow-md transition hover:bg-agri-400"
              >
                <span>Open Command Center</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/5 px-5 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
              >
                <span>Farmer Sign In</span>
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-4 text-xs text-emerald-100/75">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-agri-400" />
                <span>Karnataka Agro-Zone Ready</span>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-agri-400" />
                <span>RAG-Grounded Advisories</span>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-agri-400" />
                <span>Transparent Demo &amp; Live API</span>
              </span>
            </div>
          </motion.div>

          {/* Hero Preview Card */}
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4, delay: 0.08 }}
            className="lg:col-span-5"
          >
            <div className="rounded-2xl border border-white/15 bg-white p-6 text-slate-900 shadow-2xl">
              <div className="flex items-center justify-between border-b border-border-subtle pb-4">
                <div className="flex items-center gap-2.5">
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
                    <Sprout className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="font-display text-sm font-bold text-forest-950">
                      Platform Snapshot
                    </p>
                    <p className="text-xs text-slate-500">
                      Demo Preview &bull; Mandya, Karnataka
                    </p>
                  </div>
                </div>

                {healthLoading ? (
                  <StatusBadge label="Checking API" tone="neutral" />
                ) : healthError ? (
                  <StatusBadge label="API Offline" tone="warning" />
                ) : (
                  <StatusBadge label={`API ${health?.status || "ok"}`} tone="success" />
                )}
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-surface-canvas p-3.5">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Demo Holding
                  </p>
                  <p className="mt-1 font-display text-xl font-bold text-forest-950">
                    4.5 Acres
                  </p>
                  <p className="text-xs text-slate-500">Paddy &bull; Ragi &bull; Tur</p>
                </div>
                <div className="rounded-xl bg-surface-canvas p-3.5">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Ragi APMC
                  </p>
                  <p className="mt-1 font-display text-xl font-bold text-agri-700">
                    ₹3,890
                  </p>
                  <p className="text-xs text-slate-500">per quintal (Demo)</p>
                </div>
              </div>

              <div className="mt-3 rounded-xl border border-agri-200 bg-agri-50 p-3.5">
                <p className="text-xs font-semibold text-forest-900">
                  Sample Today&apos;s Farm Action
                </p>
                <p className="mt-1 text-xs leading-relaxed text-slate-700">
                  Apply split urea on Plot A before evening showers (35% rain
                  chance after 5 PM).
                </p>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Capabilities Grid */}
      <section id="capabilities" className="bg-surface-canvas py-16 sm:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-bold uppercase tracking-widest text-agri-700">
              Platform Capabilities
            </p>
            <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-forest-950">
              Decision support built around real farm workflows
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
              Clean, uncluttered modules that connect field planning, weather,
              market prices, and crop advisories without overwhelming farmers.
            </p>
          </div>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {CAPABILITIES.map((cap, idx) => {
              const Icon = cap.icon;
              return (
                <RevealSection key={cap.title} delay={idx * 0.04}>
                  <TiltCard className="h-full p-6" subtle>
                    <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-agri-50 text-agri-700">
                      <Icon className="h-5 w-5" />
                    </span>
                    <h3 className="mt-4 font-display text-base font-bold text-forest-950">
                      {cap.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">
                      {cap.description}
                    </p>
                  </TiltCard>
                </RevealSection>
              );
            })}
          </div>
        </div>
      </section>

      {/* Karnataka Focus & Architecture Trust */}
      <section id="karnataka-focus" className="bg-white py-16 sm:py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div
            id="architecture"
            className="grid gap-8 rounded-3xl border border-border-subtle bg-forest-900 p-8 text-white sm:p-10 lg:grid-cols-12"
          >
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-agri-300">
                <ShieldCheck className="h-4 w-4" />
                <span>Grounded &amp; Transparent Architecture</span>
              </div>
              <h2 className="mt-4 font-display text-2xl font-bold sm:text-3xl">
                Designed specifically for Karnataka&apos;s agro-climatic diversity
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-emerald-100/85 sm:text-base">
                From irrigated Cauvery basin paddy to dryland ragi, tur, and
                cotton belts, AGRONEX pairs regional package-of-practices data
                with clean financial tracking and honest system status.
              </p>
            </div>

            <div className="flex flex-col justify-between gap-4 rounded-2xl bg-forest-950/70 p-6 lg:col-span-5">
              <ul className="space-y-3 text-sm text-emerald-50/90">
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-agri-400" />
                  <span>Clear separation between Demo Preview &amp; live FastAPI data</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-agri-400" />
                  <span>No credentials or fake authentication states in client code</span>
                </li>
                <li className="flex items-start gap-2.5">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-agri-400" />
                  <span>Prepared for Phase 1–6 incremental module rollout</span>
                </li>
              </ul>

              <Link
                to="/dashboard"
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-agri-500 px-4 py-2.5 text-sm font-bold text-forest-950 transition hover:bg-agri-400"
              >
                <span>Launch Responsive Dashboard</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
