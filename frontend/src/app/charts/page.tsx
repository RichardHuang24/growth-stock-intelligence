"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { fetchWatchlistConfig } from "@/lib/api";

const TradingViewWidget = dynamic(
  () => import("@/components/TradingViewWidget"),
  { ssr: false, loading: () => <div className="h-[560px] bg-[#111114] rounded-[6px] animate-pulse" /> }
);

const MARKET_TABS = [
  { label: "S&P 500", symbol: "SPY", description: "SPDR S&P 500 ETF — broad US market proxy" },
  { label: "NASDAQ", symbol: "QQQ", description: "Invesco QQQ — NASDAQ-100 tech benchmark" },
  { label: "NDX Index", symbol: "NDX", description: "NASDAQ-100 Index (raw index level)" },
  { label: "VIX", symbol: "VIX", description: "CBOE Volatility Index — fear gauge" },
];

const INTERVAL_OPTIONS = [
  { label: "1D", value: "D" as const },
  { label: "1W", value: "W" as const },
  { label: "1H", value: "60" as const },
  { label: "15m", value: "15" as const },
];

export default function ChartsPage() {
  const [marketTab, setMarketTab] = useState(0);
  const [watchlistTab, setWatchlistTab] = useState(0);
  const [interval, setInterval] = useState<"D" | "W" | "60" | "15">("D");
  const [watchlistSymbols, setWatchlistSymbols] = useState<string[]>([]);

  useEffect(() => {
    fetchWatchlistConfig()
      .then((cfg) => setWatchlistSymbols(cfg.watchlist.map((w) => w.symbol)))
      .catch(() => setWatchlistSymbols(["NVDA", "MU", "AVGO"]));
  }, []);

  return (
    <div className="pt-8 space-y-10">
      {/* Header */}
      <div>
        <h1 className="text-[#F1F5F9] text-2xl font-bold">TradingView Charts</h1>
        <p className="text-[#94A3B8] text-sm mt-1">
          Professional interactive charts with full technical analysis tools, indicators, and drawing capabilities.
        </p>
      </div>

      {/* ── Interval picker ─────────────────────────────────────────────────── */}
      <div className="flex items-center gap-2">
        <span className="text-[#94A3B8] text-xs uppercase tracking-widest mr-1">Interval</span>
        {INTERVAL_OPTIONS.map((opt) => (
          <button
            key={opt.value}
            onClick={() => setInterval(opt.value)}
            className={`px-3 py-1 text-xs rounded transition-colors font-medium ${
              interval === opt.value
                ? "bg-[#3B82F6] text-white"
                : "bg-[#111114] border border-[#1E1E24] text-[#94A3B8] hover:text-[#F1F5F9]"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      {/* ── Market Indices Section ───────────────────────────────────────────── */}
      <section>
        <h2 className="text-[#F1F5F9] font-bold text-lg mb-4 flex items-center gap-2">
          <span className="w-1 h-5 bg-[#3B82F6] rounded-full inline-block" />
          Market Indices
        </h2>

        {/* Tab selector */}
        <div className="flex gap-1 border-b border-[#1E1E24] mb-4">
          {MARKET_TABS.map((tab, i) => (
            <button
              key={tab.symbol}
              onClick={() => setMarketTab(i)}
              className={`px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px ${
                marketTab === i
                  ? "border-[#3B82F6] text-[#F1F5F9]"
                  : "border-transparent text-[#94A3B8] hover:text-[#F1F5F9]"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Description */}
        <p className="text-[#94A3B8] text-xs mb-3">
          {MARKET_TABS[marketTab].description}
        </p>

        {/* Chart */}
        <div className="border border-[#1E1E24] rounded-[6px] overflow-hidden">
          <TradingViewWidget
            symbol={MARKET_TABS[marketTab].symbol}
            interval={interval}
            height={600}
            showToolbar
            studies={["RSI@tv-basicstudies", "MACD@tv-basicstudies", "VolumePP@tv-basicstudies"]}
          />
        </div>

        {/* Tips */}
        <p className="text-[#94A3B8] text-xs mt-2">
          Tip: Use the toolbar to add indicators (EMA, Bollinger Bands, Fibonacci retracements), draw trend lines, and change chart type. Right-click any element for more options.
        </p>
      </section>

      {/* ── Watchlist Stocks Section ─────────────────────────────────────────── */}
      <section>
        <h2 className="text-[#F1F5F9] font-bold text-lg mb-4 flex items-center gap-2">
          <span className="w-1 h-5 bg-[#8B5CF6] rounded-full inline-block" />
          Watchlist Deep Analysis
        </h2>

        {watchlistSymbols.length === 0 ? (
          <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
            <p className="text-[#94A3B8] text-sm">No stocks in watchlist. Add tickers from the Dashboard.</p>
          </div>
        ) : (
          <>
            {/* Tab selector */}
            <div className="flex gap-1 border-b border-[#1E1E24] mb-4 overflow-x-auto">
              {watchlistSymbols.map((sym, i) => (
                <button
                  key={sym}
                  onClick={() => setWatchlistTab(i)}
                  className={`px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px whitespace-nowrap ${
                    watchlistTab === i
                      ? "border-[#8B5CF6] text-[#F1F5F9]"
                      : "border-transparent text-[#94A3B8] hover:text-[#F1F5F9]"
                  }`}
                >
                  {sym}
                </button>
              ))}
            </div>

            {/* Chart + analysis grid */}
            <div className="space-y-4">
              {/* Main chart */}
              <div className="border border-[#1E1E24] rounded-[6px] overflow-hidden">
                <TradingViewWidget
                  symbol={watchlistSymbols[watchlistTab]}
                  interval={interval}
                  height={600}
                  showToolbar
                  studies={[
                    "RSI@tv-basicstudies",
                    "MACD@tv-basicstudies",
                    "BB@tv-basicstudies",
                    "EMA@tv-basicstudies",
                    "VolumePP@tv-basicstudies",
                  ]}
                />
              </div>

              {/* Multi-timeframe row */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                {(["W", "60", "15"] as const).map((tf) => (
                  <div key={tf} className="border border-[#1E1E24] rounded-[6px] overflow-hidden">
                    <div className="bg-[#111114] px-3 py-1.5 border-b border-[#1E1E24]">
                      <span className="text-[#94A3B8] text-xs">
                        {tf === "W" ? "Weekly" : tf === "60" ? "1-Hour" : "15-Min"}
                      </span>
                    </div>
                    <TradingViewWidget
                      symbol={watchlistSymbols[watchlistTab]}
                      interval={tf}
                      height={280}
                      showToolbar={false}
                      studies={["RSI@tv-basicstudies"]}
                    />
                  </div>
                ))}
              </div>

              <p className="text-[#94A3B8] text-xs">
                Multi-timeframe view: Weekly trend · 1-Hour momentum · 15-Min entry precision.
              </p>
            </div>
          </>
        )}
      </section>

      {/* ── Sector ETF Comparison ────────────────────────────────────────────── */}
      <section>
        <h2 className="text-[#F1F5F9] font-bold text-lg mb-4 flex items-center gap-2">
          <span className="w-1 h-5 bg-[#F59E0B] rounded-full inline-block" />
          Sector ETF Comparison
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {[
            { symbol: "XLK", label: "Technology" },
            { symbol: "SMH", label: "Semiconductors" },
            { symbol: "SOXX", label: "Semi SOX Index" },
            { symbol: "ARKK", label: "ARKK Innovation" },
          ].map((etf) => (
            <div key={etf.symbol} className="border border-[#1E1E24] rounded-[6px] overflow-hidden">
              <div className="bg-[#111114] px-3 py-1.5 border-b border-[#1E1E24] flex items-center justify-between">
                <span className="text-[#F1F5F9] text-xs font-semibold">{etf.symbol}</span>
                <span className="text-[#94A3B8] text-xs">{etf.label}</span>
              </div>
              <TradingViewWidget
                symbol={etf.symbol}
                interval={interval}
                height={300}
                showToolbar={false}
                studies={["RSI@tv-basicstudies"]}
              />
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
