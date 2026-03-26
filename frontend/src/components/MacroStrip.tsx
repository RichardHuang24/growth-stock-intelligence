"use client";

import type { MacroOutput } from "@/lib/types";

interface MacroStripProps {
  macro: MacroOutput | null;
  spyPct?: number | null;
}

function EnvironmentBadge({ environment }: { environment: string }) {
  const config = {
    favourable: "bg-green-600/20 text-green-400 border-green-500/40",
    neutral: "bg-yellow-600/20 text-yellow-400 border-yellow-500/40",
    unfavourable: "bg-red-600/20 text-red-400 border-red-500/40",
  }[environment] ?? "bg-gray-600/20 text-gray-400 border-gray-500/40";

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 text-xs font-semibold tracking-widest rounded border ${config}`}
    >
      {environment.toUpperCase()}
    </span>
  );
}

function Pill({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div className="flex items-center gap-1.5 text-sm">
      <span className="text-[#94A3B8]">{label}</span>
      <span className={`font-medium ${color ?? "text-[#F1F5F9]"}`}>{value}</span>
    </div>
  );
}

export default function MacroStrip({ macro, spyPct }: MacroStripProps) {
  if (!macro) {
    return (
      <div
        className="sticky top-0 z-50 w-full border-b border-[#1E1E24] bg-[#0A0A0B]/95 backdrop-blur px-6 py-2.5"
        style={{ minHeight: 44 }}
      >
        <p className="text-[#94A3B8] text-sm">Macro data loading…</p>
      </div>
    );
  }

  const spy1d = macro.spy_1d_pct ?? spyPct ?? null;
  const spyColor =
    spy1d == null ? "text-[#F1F5F9]" : spy1d >= 0 ? "text-green-400" : "text-red-400";
  const spyLabel = macro.spy_price
    ? `$${macro.spy_price.toFixed(2)}${spy1d != null ? ` (${spy1d >= 0 ? "+" : ""}${spy1d.toFixed(2)}%)` : ""}`
    : spy1d != null ? `${spy1d >= 0 ? "+" : ""}${spy1d.toFixed(2)}%` : "—";

  const qqq1d = macro.qqq_1d_pct ?? null;
  const qqqColor = qqq1d == null ? "text-[#F1F5F9]" : qqq1d >= 0 ? "text-green-400" : "text-red-400";
  const qqqLabel = macro.qqq_price
    ? `$${macro.qqq_price.toFixed(2)}${qqq1d != null ? ` (${qqq1d >= 0 ? "+" : ""}${qqq1d.toFixed(2)}%)` : ""}`
    : "—";

  const vixColor =
    macro.vix_regime === "complacency"
      ? "text-green-400"
      : macro.vix_regime === "fear"
      ? "text-red-400"
      : "text-yellow-400";

  const yieldColor =
    macro.yield_curve === "inverted"
      ? "text-red-400"
      : macro.yield_curve === "normal"
      ? "text-green-400"
      : "text-yellow-400";

  return (
    <div
      className="sticky top-0 z-50 w-full border-b border-[#1E1E24] bg-[#0A0A0B]/95 backdrop-blur"
    >
      <div className="flex items-center gap-5 px-6 py-2.5 overflow-x-auto scrollbar-none">
        {/* Regime badge */}
        <EnvironmentBadge environment={macro.environment} />

        <div className="h-4 w-px bg-[#1E1E24] shrink-0" />

        <Pill label="SPY" value={spyLabel} color={spyColor} />

        <div className="h-4 w-px bg-[#1E1E24] shrink-0" />

        <Pill label="QQQ" value={qqqLabel} color={qqqColor} />

        <div className="h-4 w-px bg-[#1E1E24] shrink-0" />

        <Pill
          label="VIX"
          value={macro.vix_level ? `${macro.vix_level.toFixed(1)} · ${macro.vix_regime.toUpperCase()}` : macro.vix_regime.toUpperCase()}
          color={vixColor}
        />

        <div className="h-4 w-px bg-[#1E1E24] shrink-0" />

        <Pill
          label="Fed"
          value={`${macro.fed_stance.toUpperCase()} · ${macro.rate_direction.toUpperCase()}`}
        />

        <div className="h-4 w-px bg-[#1E1E24] shrink-0" />

        <Pill
          label="Yield Curve"
          value={macro.yield_curve.toUpperCase()}
          color={yieldColor}
        />

        <div className="h-4 w-px bg-[#1E1E24] shrink-0" />

        <Pill
          label="SPY Trend"
          value={macro.spy_posture.replace(/_/g, " ").toUpperCase()}
          color={
            macro.spy_posture === "above_200ma" ? "text-green-400" : "text-red-400"
          }
        />

        <div className="h-4 w-px bg-[#1E1E24] shrink-0 hidden xl:block" />

        {/* Backdrop one-liner */}
        <p className="hidden xl:block text-[#94A3B8] text-xs truncate max-w-xs">
          {macro.growth_stock_backdrop.split(".")[0]}.
        </p>
      </div>
    </div>
  );
}
