import { CheckCircle2, CloudSun, Microscope, ShieldCheck, Wallet } from "lucide-react";
import { AgronexLogo } from "./AgronexLogo";

export function AuthVisualPanel({
  headline = "Smart Farming Intelligence for Karnataka.",
  subtext = "Real-time taluk weather, APMC mandi rates, AI Crop Doctor leaf screening, and connected INR farm finance.",
}) {
  return (
    <div className="relative hidden flex-col justify-between overflow-hidden rounded-3xl bg-gradient-to-br from-forest-950 via-forest-900 to-forest-800 p-8 text-white shadow-2xl lg:col-span-6 lg:flex animate-aurora">
      {/* Subtle Botanical & Terraced Field SVG Artwork */}
      <svg
        aria-hidden="true"
        viewBox="0 0 480 420"
        className="pointer-events-none absolute -bottom-12 -right-10 h-80 w-96 opacity-20 animate-float-slow"
        fill="none"
      >
        <path
          d="M20 390C120 315 260 295 460 375M10 330C125 252 280 235 470 315M45 270C160 198 300 185 460 255"
          stroke="#5BC284"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <path
          d="M325 72C278 108 258 158 262 204C266 234 294 252 330 252C368 252 396 228 400 190C404 146 378 102 325 72Z"
          fill="#5BC284"
          fillOpacity="0.4"
        />
        <path
          d="M326 122V252M326 182L288 150M326 210L366 176"
          stroke="#E3F4E8"
          strokeWidth="3.2"
          strokeLinecap="round"
        />
      </svg>

      <div className="relative z-10">
        <AgronexLogo dark subtitle="Karnataka Precision Agriculture" />
        <h2 className="mt-8 font-display text-3xl font-extrabold leading-tight tracking-tight text-white">
          {headline}
        </h2>
        <p className="mt-3 max-w-md text-sm leading-relaxed text-emerald-100/85">
          {subtext}
        </p>
      </div>

      <div className="relative z-10 mt-10 grid grid-cols-2 gap-3 text-xs">
        <div className="rounded-2xl border border-white/10 bg-white/8 p-3.5 backdrop-blur-sm">
          <Microscope className="h-4 w-4 text-agri-400" />
          <p className="mt-2 font-semibold text-white">AI Crop Doctor</p>
          <p className="mt-0.5 text-[11px] text-emerald-100/75">
            Visual leaf screening &amp; symptom clarity
          </p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/8 p-3.5 backdrop-blur-sm">
          <CloudSun className="h-4 w-4 text-agri-400" />
          <p className="mt-2 font-semibold text-white">Taluk Weather</p>
          <p className="mt-0.5 text-[11px] text-emerald-100/75">
            7-day Open-Meteo alerts for your fields
          </p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/8 p-3.5 backdrop-blur-sm">
          <Wallet className="h-4 w-4 text-agri-400" />
          <p className="mt-2 font-semibold text-white">Connected Finance</p>
          <p className="mt-0.5 text-[11px] text-emerald-100/75">
            Expenses, sales, P&amp;L &amp; PDF reports
          </p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/8 p-3.5 backdrop-blur-sm">
          <ShieldCheck className="h-4 w-4 text-agri-400" />
          <p className="mt-2 font-semibold text-white">12 Indian Languages</p>
          <p className="mt-0.5 text-[11px] text-emerald-100/75">
            Voice &amp; multilingual farming guidance
          </p>
        </div>
      </div>

      <div className="relative z-10 mt-8 flex items-center gap-2 border-t border-white/10 pt-4 text-[11px] text-emerald-100/75">
        <CheckCircle2 className="h-3.5 w-3.5 text-agri-400" />
        <span>Authenticated via Supabase Auth &bull; Strict per-farmer data isolation</span>
      </div>
    </div>
  );
}
