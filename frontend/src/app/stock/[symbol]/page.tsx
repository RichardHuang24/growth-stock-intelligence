"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import dynamic from "next/dynamic";
import SynthesisPanel from "@/components/SynthesisPanel";
import AnalysisProgress from "@/components/AnalysisProgress";
import { fetchStockAnalysis } from "@/lib/api";
import type { StockAnalysisResponse } from "@/lib/types";

const TechnicalChart = dynamic(() => import("@/components/TechnicalChart"), {
  ssr: false,
  loading: () => (
    <div className="w-full h-[720px] bg-[#111114] border border-[#1E1E24] rounded-[6px] flex items-center justify-center">
      <p className="text-[#94A3B8] animate-pulse">Loading chart…</p>
    </div>
  ),
});

function DataRow({
  label,
  value,
  highlight,
}: {
  label: string;
  value: string | number | boolean | null | undefined;
  highlight?: "green" | "red" | "blue";
}) {
  const colorClass =
    highlight === "green"
      ? "text-green-400"
      : highlight === "red"
      ? "text-red-400"
      : highlight === "blue"
      ? "text-[#3B82F6]"
      : "text-[#F1F5F9]";

  const formatted =
    value === null || value === undefined
      ? "N/A"
      : typeof value === "boolean"
      ? value
        ? "Yes"
        : "No"
      : typeof value === "number"
      ? value % 1 !== 0
        ? value.toFixed(2)
        : value.toString()
      : String(value);

  return (
    <div className="flex items-center justify-between py-2 border-b border-[#1E1E24] last:border-0">
      <span className="text-[#94A3B8] text-sm">{label}</span>
      <span className={`text-sm font-medium ${colorClass}`}>{formatted}</span>
    </div>
  );
}

export default function StockPage() {
  const params = useParams();
  const symbol = (params?.symbol as string)?.toUpperCase();

  const [analysis, setAnalysis] = useState<StockAnalysisResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showProgress, setShowProgress] = useState(false);

  const loadAnalysis = async () => {
    if (!symbol) return;
    try {
      setLoading(true);
      const data = await fetchStockAnalysis(symbol);
      setAnalysis(data);
      setError(null);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load analysis");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalysis();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [symbol]);

  const handleAnalysisComplete = async () => {
    await loadAnalysis();
    setShowProgress(false);
  };

  if (loading) {
    return (
      <div className="pt-10 text-center">
        <p className="text-[#94A3B8] animate-pulse">Loading analysis for {symbol}…</p>
      </div>
    );
  }

  if (error || !analysis) {
    return (
      <div className="pt-10 space-y-4">
        <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
          <h1 className="text-[#F1F5F9] text-xl font-bold mb-2">{symbol}</h1>
          <p className="text-[#94A3B8] text-sm mb-6">
            {error || "No analysis found"} — run a single-stock analysis to generate data.
          </p>
          <button
            onClick={() => setShowProgress(true)}
            className="bg-[#3B82F6] text-white text-sm font-medium px-6 py-2.5 rounded hover:bg-blue-500 transition-colors"
          >
            Analyse {symbol}
          </button>
        </div>
        {showProgress && (
          <AnalysisProgress
            onComplete={handleAnalysisComplete}
            onError={(msg) => setError(msg)}
          />
        )}
      </div>
    );
  }

  const { synthesis, fundamental, technical } = analysis;

  return (
    <div className="pt-8 space-y-8">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-[#F1F5F9] text-2xl font-bold tracking-tight">
            {symbol}
            {synthesis?.company_name && (
              <span className="text-[#94A3B8] font-normal text-base ml-3">
                {synthesis.company_name}
              </span>
            )}
          </h1>
          {analysis.generated_at && (
            <p className="text-[#94A3B8] text-sm mt-1">
              Analysis from{" "}
              {new Date(analysis.generated_at).toLocaleString("en-US", {
                dateStyle: "medium",
                timeStyle: "short",
              })}
            </p>
          )}
        </div>
        <button
          onClick={() => setShowProgress(!showProgress)}
          className="border border-[#1E1E24] text-[#94A3B8] text-sm px-4 py-2 rounded hover:border-[#3B82F6]/40 hover:text-[#F1F5F9] transition-colors"
        >
          Re-analyse
        </button>
      </div>

      {showProgress && (
        <AnalysisProgress
          onComplete={handleAnalysisComplete}
          onError={(msg) => setError(msg)}
        />
      )}

      {/* Synthesis panel */}
      {synthesis && <SynthesisPanel synthesis={synthesis} />}

      {/* Technical chart */}
      {technical && technical.close_series.length > 0 && (
        <div className="space-y-2">
          <h2 className="text-[#F1F5F9] font-semibold">Technical Chart (60D)</h2>
          <TechnicalChart technical={technical} />
          {technical.chart_narrative && (
            <p className="text-[#94A3B8] text-sm leading-7 mt-2">
              {technical.chart_narrative}
            </p>
          )}
        </div>
      )}

      {/* Fundamental + SA two-column */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Fundamentals */}
        {fundamental && (
          <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-5">
            <h2 className="text-[#F1F5F9] font-semibold mb-4">Fundamentals</h2>
            <DataRow
              label="Revenue Growth YoY"
              value={`${(fundamental.revenue_growth_yoy * 100).toFixed(1)}%`}
              highlight={fundamental.revenue_growth_yoy > 0 ? "green" : "red"}
            />
            <DataRow label="Revenue Trend" value={fundamental.revenue_trend} />
            <DataRow label="Gross Margin Trend" value={fundamental.gross_margin_trend} />
            <DataRow
              label="EPS Beat Rate (8Q)"
              value={`${(fundamental.eps_beat_rate_8q * 100).toFixed(0)}%`}
              highlight={fundamental.eps_beat_rate_8q >= 0.75 ? "green" : undefined}
            />
            <DataRow label="Guidance Tone" value={fundamental.guidance_tone} />
            <DataRow label="Management Signal" value={fundamental.management_signal} />
            <DataRow
              label="Thesis Intact"
              value={fundamental.thesis_intact}
              highlight={fundamental.thesis_intact ? "green" : "red"}
            />
            <DataRow label="Next Earnings" value={fundamental.next_earnings_date} />
            <DataRow label="Next Catalyst" value={fundamental.next_catalyst} />
            {fundamental.valuation_comment && (
              <div className="mt-4 pt-4 border-t border-[#1E1E24]">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  Valuation
                </p>
                <p className="text-[#F1F5F9] text-sm leading-6">
                  {fundamental.valuation_comment}
                </p>
              </div>
            )}
            {fundamental.moat_description && (
              <div className="mt-4">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  Competitive Moat
                </p>
                <p className="text-[#F1F5F9] text-sm leading-6">
                  {fundamental.moat_description}
                </p>
              </div>
            )}
            {fundamental.key_risks.length > 0 && (
              <div className="mt-4">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  Key Risks
                </p>
                <ul className="space-y-1">
                  {fundamental.key_risks.map((r, i) => (
                    <li
                      key={i}
                      className="text-sm text-[#F1F5F9] flex items-start gap-2"
                    >
                      <span className="text-red-400 mt-1 text-xs">▸</span>
                      {r}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Technical snapshot */}
        {technical && (
          <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-5">
            <h2 className="text-[#F1F5F9] font-semibold mb-4">
              Technical Snapshot
            </h2>
            <DataRow label="Primary Trend" value={technical.primary_trend} />
            <DataRow label="Monthly Trend" value={technical.monthly_trend} />
            <DataRow label="Weekly Trend" value={technical.weekly_trend} />
            <DataRow label="Daily Trend" value={technical.daily_trend} />
            <DataRow
              label="Price vs 52W High"
              value={`${technical.price_vs_52w_pct.toFixed(1)}%`}
              highlight={technical.price_vs_52w_pct > -10 ? "green" : "red"}
            />
            <DataRow label="EMA Alignment" value={technical.ema_alignment} />
            <DataRow
              label="RSI(14)"
              value={technical.rsi.toFixed(1)}
              highlight={
                technical.rsi > 70
                  ? "red"
                  : technical.rsi < 30
                  ? "green"
                  : undefined
              }
            />
            <DataRow label="Pattern" value={technical.pattern_detected} />

            {technical.rsi_context && (
              <div className="mt-4 pt-4 border-t border-[#1E1E24]">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  RSI Context
                </p>
                <p className="text-[#F1F5F9] text-sm">{technical.rsi_context}</p>
              </div>
            )}
            {technical.macd_context && (
              <div className="mt-3">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  MACD Context
                </p>
                <p className="text-[#F1F5F9] text-sm">{technical.macd_context}</p>
              </div>
            )}
            {technical.volume_context && (
              <div className="mt-3">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  Volume Context
                </p>
                <p className="text-[#F1F5F9] text-sm">{technical.volume_context}</p>
              </div>
            )}

            {technical.key_support_levels.length > 0 && (
              <div className="mt-4">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  Support Levels
                </p>
                <div className="flex gap-2 flex-wrap">
                  {technical.key_support_levels.map((l, i) => (
                    <span
                      key={i}
                      className="text-green-400 text-xs bg-green-900/10 border border-green-500/20 px-2 py-0.5 rounded"
                    >
                      ${l}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {technical.key_resistance_levels.length > 0 && (
              <div className="mt-3">
                <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                  Resistance Levels
                </p>
                <div className="flex gap-2 flex-wrap">
                  {technical.key_resistance_levels.map((l, i) => (
                    <span
                      key={i}
                      className="text-red-400 text-xs bg-red-900/10 border border-red-500/20 px-2 py-0.5 rounded"
                    >
                      ${l}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
