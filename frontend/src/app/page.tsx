"use client";

import { useEffect, useRef, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import MacroStrip from "@/components/MacroStrip";
import WatchlistCard from "@/components/WatchlistCard";
import AnalysisProgress from "@/components/AnalysisProgress";
import { fetchDashboard, fetchWatchlistConfig, updateWatchlist } from "@/lib/api";
import type { DashboardResponse } from "@/lib/types";

const TradingViewWidget = dynamic(
  () => import("@/components/TradingViewWidget"),
  { ssr: false, loading: () => <div className="h-[420px] bg-[#111114] rounded-[6px] animate-pulse" /> }
);

function CollapsibleSection({
  title,
  children,
  defaultOpen = false,
}: {
  title: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <div className="border border-[#1E1E24] rounded-[6px] overflow-hidden">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-5 py-3.5 bg-[#111114] hover:bg-[#111114]/80 transition-colors"
      >
        <span className="text-[#F1F5F9] font-semibold text-sm">{title}</span>
        <span className="text-[#94A3B8] text-lg">{open ? "−" : "+"}</span>
      </button>
      {open && <div className="bg-[#111114] px-5 pb-5 pt-2">{children}</div>}
    </div>
  );
}

export default function DashboardPage() {
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showProgress, setShowProgress] = useState(false);
  const [addTicker, setAddTicker] = useState("");
  const [addStatus, setAddStatus] = useState<"idle" | "saving" | "done" | "error">("idle");
  const [addMsg, setAddMsg] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);

  const loadDashboard = async () => {
    try {
      setLoading(true);
      const data = await fetchDashboard();
      setDashboard(data);
      setError(null);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load dashboard");
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const handleAnalysisComplete = async (_reportId: string) => {
    await loadDashboard();
    setShowProgress(false);
  };

  const handleAddStock = async (e: React.FormEvent) => {
    e.preventDefault();
    const ticker = addTicker.trim().toUpperCase();
    if (!ticker) return;

    setAddStatus("saving");
    setAddMsg("");
    try {
      // Fetch current watchlist config
      const config = await fetchWatchlistConfig();
      const alreadyIn = config.watchlist.some(
        (w) => w.symbol.toUpperCase() === ticker
      );
      if (alreadyIn) {
        setAddStatus("error");
        setAddMsg(`${ticker} is already in the watchlist.`);
        return;
      }
      // Append the new ticker
      const updated = [
        ...config.watchlist,
        { symbol: ticker, company: ticker, sector: "unknown", thesis_one_liner: "" },
      ];
      await updateWatchlist({ watchlist: updated });
      setAddStatus("done");
      setAddMsg(`${ticker} added! Run Analysis to include it.`);
      setAddTicker("");
    } catch {
      setAddStatus("error");
      setAddMsg("Failed to update watchlist — is the backend running?");
    } finally {
      setTimeout(() => {
        setAddStatus("idle");
        setAddMsg("");
      }, 4000);
    }
  };

  return (
    <>
      {/* Macro strip (sticky) */}
      <MacroStrip macro={dashboard?.macro ?? null} />

      <div className="pt-8 space-y-8">
        {/* Page header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-[#F1F5F9] text-2xl font-bold">Dashboard</h1>
            {dashboard?.generated_at && (
              <p className="text-[#94A3B8] text-sm mt-1">
                Last updated{" "}
                {new Date(dashboard.generated_at).toLocaleString("en-US", {
                  dateStyle: "medium",
                  timeStyle: "short",
                })}
              </p>
            )}
          </div>
          <button
            onClick={() => setShowProgress(!showProgress)}
            className="bg-[#3B82F6] text-white text-sm font-medium px-4 py-2 rounded hover:bg-blue-500 transition-colors"
          >
            {showProgress ? "Hide Progress" : "Run Analysis"}
          </button>
        </div>

        {/* Analysis progress panel */}
        {showProgress && (
          <AnalysisProgress
            onComplete={handleAnalysisComplete}
            onError={(msg) => setError(msg)}
          />
        )}

        {/* Error state */}
        {error && !loading && !dashboard && (
          <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
            <p className="text-[#94A3B8] text-sm mb-4">{error}</p>
            <p className="text-[#94A3B8] text-xs mb-6">
              No analysis has been run yet. Click below to start.
            </p>
            <button
              onClick={() => setShowProgress(true)}
              className="bg-[#3B82F6] text-white text-sm font-medium px-6 py-2.5 rounded hover:bg-blue-500 transition-colors"
            >
              Run First Analysis
            </button>
          </div>
        )}

        {/* Loading state */}
        {loading && (
          <div className="text-center py-16">
            <p className="text-[#94A3B8] animate-pulse">Loading…</p>
          </div>
        )}

        {dashboard && (
          <>
            {/* Market Overview — SPY / QQQ / Macro backdrop */}
            {dashboard.macro && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  {
                    label: "S&P 500 (SPY)",
                    price: dashboard.macro.spy_price,
                    pct: dashboard.macro.spy_1d_pct,
                    sub: dashboard.macro.spy_3m_pct != null ? `3M: ${dashboard.macro.spy_3m_pct >= 0 ? "+" : ""}${dashboard.macro.spy_3m_pct.toFixed(1)}%` : null,
                  },
                  {
                    label: "NASDAQ (QQQ)",
                    price: dashboard.macro.qqq_price,
                    pct: dashboard.macro.qqq_1d_pct,
                    sub: dashboard.macro.qqq_1m_pct != null ? `1M: ${dashboard.macro.qqq_1m_pct >= 0 ? "+" : ""}${dashboard.macro.qqq_1m_pct.toFixed(1)}%` : null,
                  },
                  {
                    label: "VIX",
                    price: dashboard.macro.vix_level,
                    pct: null,
                    sub: dashboard.macro.vix_regime.toUpperCase(),
                    isVix: true,
                  },
                  {
                    label: "Environment",
                    price: null,
                    pct: null,
                    badge: dashboard.macro.environment,
                    sub: `Fed: ${dashboard.macro.fed_stance} · ${dashboard.macro.rate_direction}`,
                  },
                ].map((item) => (
                  <div
                    key={item.label}
                    className="bg-[#111114] border border-[#1E1E24] rounded-[6px] px-4 py-3"
                  >
                    <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-1">
                      {item.label}
                    </p>
                    {item.badge ? (
                      <p
                        className={`font-bold text-lg ${
                          item.badge === "favourable"
                            ? "text-green-400"
                            : item.badge === "unfavourable"
                            ? "text-red-400"
                            : "text-yellow-400"
                        }`}
                      >
                        {item.badge.toUpperCase()}
                      </p>
                    ) : item.price != null ? (
                      <p className="text-[#F1F5F9] font-bold text-lg">
                        ${item.price.toFixed(2)}
                        {item.pct != null && (
                          <span
                            className={`ml-2 text-sm font-semibold ${
                              item.pct >= 0 ? "text-green-400" : "text-red-400"
                            }`}
                          >
                            {item.pct >= 0 ? "+" : ""}
                            {item.pct.toFixed(2)}%
                          </span>
                        )}
                      </p>
                    ) : (
                      <p className="text-[#F1F5F9] font-bold text-lg">—</p>
                    )}
                    {item.sub && (
                      <p className="text-[#94A3B8] text-xs mt-0.5">{item.sub}</p>
                    )}
                  </div>
                ))}
              </div>
            )}

            {/* Macro backdrop narrative */}
            {dashboard.macro?.growth_stock_backdrop && (
              <CollapsibleSection title="Macro Backdrop" defaultOpen>
                <p className="text-[#F1F5F9] text-sm leading-7 mb-4">
                  {dashboard.macro.growth_stock_backdrop}
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-3">
                  {dashboard.macro.key_risks.length > 0 && (
                    <div>
                      <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">Key Risks</p>
                      <ul className="space-y-1">
                        {dashboard.macro.key_risks.map((r, i) => (
                          <li key={i} className="text-red-400 text-sm flex gap-2">
                            <span>▸</span><span>{r}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {dashboard.macro.key_tailwinds.length > 0 && (
                    <div>
                      <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">Key Tailwinds</p>
                      <ul className="space-y-1">
                        {dashboard.macro.key_tailwinds.map((t, i) => (
                          <li key={i} className="text-green-400 text-sm flex gap-2">
                            <span>▸</span><span>{t}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </CollapsibleSection>
            )}

            {/* Sector snapshot */}
            {dashboard.sector && (
              <CollapsibleSection title="Sector Snapshot" defaultOpen>
                <p className="text-[#F1F5F9] text-sm leading-7 mb-4">
                  {dashboard.sector.sector_narrative}
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div>
                    <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                      Strongest
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {dashboard.sector.strongest_sectors.map((s) => (
                        <span
                          key={s}
                          className="text-xs bg-green-900/20 text-green-400 border border-green-500/30 px-2 py-0.5 rounded"
                        >
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                      Weakest
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {dashboard.sector.weakest_sectors.map((s) => (
                        <span
                          key={s}
                          className="text-xs bg-red-900/20 text-red-400 border border-red-500/30 px-2 py-0.5 rounded"
                        >
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div>
                    <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                      Themes
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {dashboard.sector.dominant_themes.map((t) => (
                        <span
                          key={t}
                          className="text-xs bg-blue-900/20 text-blue-400 border border-blue-500/30 px-2 py-0.5 rounded"
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </CollapsibleSection>
            )}

            {/* Watchlist cards grid */}
            <div>
              <div className="flex items-center justify-between mb-4 gap-4">
                <h2 className="text-[#F1F5F9] font-semibold text-lg shrink-0">
                  Watchlist
                </h2>
                {/* Inline add-stock form */}
                <form onSubmit={handleAddStock} className="flex items-center gap-2">
                  <input
                    ref={inputRef}
                    type="text"
                    value={addTicker}
                    onChange={(e) => setAddTicker(e.target.value.toUpperCase())}
                    placeholder="Add ticker, e.g. AAPL"
                    maxLength={10}
                    className="bg-[#111114] border border-[#1E1E24] rounded text-[#F1F5F9] placeholder-[#94A3B8] text-sm px-3 py-1.5 w-44 focus:outline-none focus:border-[#3B82F6] transition-colors"
                  />
                  <button
                    type="submit"
                    disabled={addStatus === "saving" || !addTicker.trim()}
                    className="bg-[#3B82F6] disabled:opacity-40 text-white text-sm font-medium px-3 py-1.5 rounded hover:bg-blue-500 transition-colors"
                  >
                    {addStatus === "saving" ? "Adding…" : "+ Add"}
                  </button>
                </form>
              </div>

              {/* Status message */}
              {addMsg && (
                <p className={`text-xs mb-3 ${addStatus === "error" ? "text-red-400" : "text-green-400"}`}>
                  {addMsg}
                </p>
              )}

              {dashboard.watchlist_cards.length > 0 ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {dashboard.watchlist_cards.map((card) => (
                    <WatchlistCard key={card.symbol} card={card} />
                  ))}
                </div>
              ) : (
                <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
                  <p className="text-[#94A3B8] text-sm">
                    No stocks in watchlist yet. Add a ticker above and run analysis.
                  </p>
                </div>
              )}
            </div>

            {/* TradingView Charts Section */}
            <CollapsibleSection title="TradingView Charts — SPY · QQQ · Watchlist" defaultOpen>
              <div className="space-y-4">
                {/* Market tabs */}
                <div className="flex gap-2 flex-wrap">
                  {[
                    { label: "SPY (S&P 500)", sym: "SPY" },
                    { label: "QQQ (NASDAQ)", sym: "QQQ" },
                  ].map(({ label, sym }) => (
                    <span key={sym} className="text-[#94A3B8] text-xs">{label}</span>
                  ))}
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <p className="text-[#94A3B8] text-xs mb-2">S&P 500 — SPY</p>
                    <TradingViewWidget symbol="SPY" interval="D" height={420} showToolbar />
                  </div>
                  <div>
                    <p className="text-[#94A3B8] text-xs mb-2">NASDAQ 100 — QQQ</p>
                    <TradingViewWidget symbol="QQQ" interval="D" height={420} showToolbar />
                  </div>
                </div>
                {dashboard.watchlist_cards.length > 0 && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {dashboard.watchlist_cards.slice(0, 4).map((card) => (
                      <div key={card.symbol}>
                        <p className="text-[#94A3B8] text-xs mb-2">{card.company_name} — {card.symbol}</p>
                        <TradingViewWidget symbol={card.symbol} interval="D" height={380} showToolbar={false} studies={["RSI@tv-basicstudies", "MACD@tv-basicstudies"]} />
                      </div>
                    ))}
                  </div>
                )}
                <div className="flex justify-end">
                  <Link
                    href="/charts"
                    className="text-[#3B82F6] text-sm hover:underline"
                  >
                    Open full charts page with multi-timeframe analysis →
                  </Link>
                </div>
              </div>
            </CollapsibleSection>

            {/* Seeking Alpha Section */}
            <CollapsibleSection title="Seeking Alpha — Deep Value Intelligence">
              <div className="space-y-4">
                {dashboard.sa_highlights.analyst_consensus ? (
                  <>
                    <div className="border border-[#FF6B00]/30 bg-[#FF6B00]/5 rounded p-4">
                      <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">Deep Value Analysis Consensus</p>
                      <p className="text-[#F1F5F9] text-sm leading-7">{dashboard.sa_highlights.analyst_consensus}</p>
                    </div>
                    {dashboard.sa_highlights.strong_buy_picks.length > 0 && (
                      <div>
                        <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">Strong Buy Picks</p>
                        <ul className="space-y-2">
                          {dashboard.sa_highlights.strong_buy_picks.map((p, i) => (
                            <li key={i} className="flex items-start gap-2 text-sm">
                              <span className="text-green-400 font-bold">{p.symbol}</span>
                              <span className="text-[#94A3B8]">—</span>
                              <span className="text-[#F1F5F9]">{p.rationale}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </>
                ) : (
                  <p className="text-[#94A3B8] text-sm">
                    Run Analysis to generate Deep Value insights from Seeking Alpha news.
                  </p>
                )}
                <div className="flex justify-end">
                  <Link href="/seeking-alpha" className="text-[#FF6B00] text-sm hover:underline">
                    Open full SA Intelligence page →
                  </Link>
                </div>
              </div>
            </CollapsibleSection>

            {/* Legacy SA highlights — now replaced by above, keep for new candidates */}
            {dashboard.sa_highlights.analyst_consensus && (
              <CollapsibleSection title="Seeking Alpha Highlights">
                <p className="text-[#F1F5F9] text-sm leading-7 mb-4">
                  {dashboard.sa_highlights.analyst_consensus}
                </p>

                {dashboard.sa_highlights.strong_buy_picks.length > 0 && (
                  <div className="mb-4">
                    <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                      Strong Buy Picks
                    </p>
                    <ul className="space-y-2">
                      {dashboard.sa_highlights.strong_buy_picks.map((p, i) => (
                        <li
                          key={i}
                          className="flex items-start gap-2 text-sm"
                        >
                          <span className="text-green-400 font-bold">
                            {p.symbol}
                          </span>
                          <span className="text-[#94A3B8]">—</span>
                          <span className="text-[#F1F5F9]">{p.rationale}</span>
                          <span className="text-[#94A3B8] text-xs ml-auto shrink-0">
                            {p.analyst}
                          </span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {dashboard.sa_highlights.rating_changes.length > 0 && (
                  <div>
                    <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-2">
                      Rating Changes
                    </p>
                    <ul className="space-y-1.5">
                      {dashboard.sa_highlights.rating_changes.map((c, i) => (
                        <li key={i} className="text-sm flex items-center gap-2">
                          <span className="text-[#F1F5F9] font-semibold">
                            {c.symbol}
                          </span>
                          <span className="text-[#94A3B8] uppercase text-xs">
                            {c.from_rating}
                          </span>
                          <span className="text-[#94A3B8]">→</span>
                          <span className="text-green-400 uppercase text-xs font-semibold">
                            {c.to_rating}
                          </span>
                          <span className="text-[#94A3B8] text-xs">{c.reason}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </CollapsibleSection>
            )}

            {/* New candidates */}
            {dashboard.sa_highlights.new_candidates.length > 0 && (
              <CollapsibleSection title="New Candidates">
                <ul className="space-y-3">
                  {dashboard.sa_highlights.new_candidates.map((c, i) => (
                    <li
                      key={i}
                      className="bg-[#0A0A0B] rounded p-3 flex items-start gap-3"
                    >
                      <span className="text-[#3B82F6] font-bold text-sm w-16 shrink-0">
                        {c.symbol}
                      </span>
                      <p className="text-[#94A3B8] text-sm">{c.thesis}</p>
                    </li>
                  ))}
                </ul>
              </CollapsibleSection>
            )}
          </>
        )}
      </div>
    </>
  );
}
