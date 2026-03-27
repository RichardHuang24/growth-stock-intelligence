"use client";

import { useEffect, useState } from "react";
import { fetchSANews, fetchDashboard } from "@/lib/api";
import type { SANewsItem, SANewsResponse, DashboardResponse } from "@/lib/types";

function formatDate(dateStr: string): string {
  if (!dateStr) return "";
  try {
    return new Date(dateStr).toLocaleString("en-US", {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
      hour12: true,
    });
  } catch {
    return dateStr;
  }
}

function RatingBadge({ rating }: { rating: string }) {
  const r = rating.toLowerCase().replace(" ", "_");
  const cfg: Record<string, string> = {
    strong_buy: "bg-green-900/30 text-green-400 border-green-500/40",
    buy: "bg-emerald-900/20 text-emerald-400 border-emerald-500/30",
    hold: "bg-yellow-900/20 text-yellow-400 border-yellow-500/30",
    sell: "bg-orange-900/20 text-orange-400 border-orange-500/30",
    strong_sell: "bg-red-900/30 text-red-400 border-red-500/40",
  };
  return (
    <span className={`inline-block px-2 py-0.5 text-xs font-semibold rounded border ${cfg[r] ?? "bg-gray-800 text-gray-400 border-gray-600"}`}>
      {rating.replace("_", " ").toUpperCase()}
    </span>
  );
}

function SANewsCard({ item }: { item: SANewsItem }) {
  return (
    <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-4 hover:border-[#3B82F6]/30 transition-colors">
      <div className="flex items-start gap-3">
        {item.image_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={item.image_url}
            alt=""
            className="w-14 h-14 object-cover rounded shrink-0 opacity-80"
            onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
          />
        )}
        <div className="flex-1 min-w-0">
          <p className="text-[#F1F5F9] text-sm font-medium leading-snug line-clamp-2">
            {item.title}
          </p>
          {item.content && (
            <p className="text-[#94A3B8] text-xs leading-relaxed mt-1 line-clamp-2">
              {item.content}
            </p>
          )}
          <div className="flex items-center flex-wrap gap-2 mt-2">
            <span className="text-[#94A3B8] text-xs">Seeking Alpha</span>
            {item.publish_on && (
              <>
                <span className="text-[#1E1E24]">·</span>
                <span className="text-[#94A3B8] text-xs">{formatDate(item.publish_on)}</span>
              </>
            )}
            {item.tickers?.slice(0, 4).map((t) => (
              <span
                key={t}
                className="text-[#3B82F6] text-xs font-medium bg-[#3B82F6]/10 px-1.5 py-0.5 rounded"
              >
                {t}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function SeekingAlphaPage() {
  const [saNews, setSANews] = useState<SANewsResponse | null>(null);
  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"all" | "watchlist" | "analysis">("analysis");
  const [showAll, setShowAll] = useState(false);

  useEffect(() => {
    Promise.all([
      fetchSANews().catch(() => null),
      fetchDashboard().catch(() => null),
    ]).then(([news, dash]) => {
      setSANews(news);
      setDashboard(dash);
      setLoading(false);
    });
  }, []);

  const refresh = () => {
    setLoading(true);
    Promise.all([
      fetchSANews().catch(() => null),
      fetchDashboard().catch(() => null),
    ]).then(([news, dash]) => {
      setSANews(news);
      setDashboard(dash);
      setLoading(false);
    });
  };

  const allItems = saNews?.items ?? [];
  const watchlistSymbols = (dashboard?.watchlist_cards ?? []).map((c) => c.symbol);
  const watchlistItems = allItems.filter((item) =>
    item.tickers?.some((t) => watchlistSymbols.includes(t))
  );

  const sa = dashboard?.sa_highlights;

  const displayItems =
    activeTab === "watchlist" ? watchlistItems :
    activeTab === "all" ? allItems : [];

  const visibleItems = showAll ? displayItems : displayItems.slice(0, 10);

  return (
    <div className="pt-8 space-y-8">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-[#F1F5F9] text-2xl font-bold flex items-center gap-3">
            <span className="bg-[#FF6B00]/20 text-[#FF6B00] text-xs font-bold px-2 py-1 rounded border border-[#FF6B00]/30">SA</span>
            Seeking Alpha Intelligence
          </h1>
          <p className="text-[#94A3B8] text-sm mt-1">
            Market news analysed through a Deep Value Investing lens · 30-day window
          </p>
          {saNews?.fetched_at && (
            <p className="text-[#94A3B8] text-xs mt-0.5">
              Last fetched: {new Date(saNews.fetched_at).toLocaleString("en-US", { dateStyle: "medium", timeStyle: "short" })}
            </p>
          )}
        </div>
        <button
          onClick={refresh}
          disabled={loading}
          className="text-sm border border-[#1E1E24] text-[#94A3B8] px-3 py-1.5 rounded hover:border-[#3B82F6]/40 hover:text-[#F1F5F9] transition-colors disabled:opacity-40"
        >
          {loading ? "Loading…" : "Refresh"}
        </button>
      </div>

      {loading && (
        <div className="py-16 text-center">
          <p className="text-[#94A3B8] animate-pulse">Fetching Seeking Alpha data…</p>
        </div>
      )}

      {!loading && (
        <>
          {/* ── Deep Value Analysis Panel ─────────────────────────────────── */}
          {sa?.analyst_consensus && (
            <div className="bg-[#111114] border border-[#FF6B00]/30 rounded-[6px] p-5 space-y-5">
              <div className="flex items-center gap-2 mb-1">
                <span className="w-2 h-2 rounded-full bg-[#FF6B00]" />
                <h2 className="text-[#F1F5F9] font-bold text-sm uppercase tracking-widest">
                  Deep Value Investing — Analyst Synthesis
                </h2>
              </div>

              {/* Consensus narrative */}
              <p className="text-[#F1F5F9] text-sm leading-7">{sa.analyst_consensus}</p>

              {/* Watchlist ratings grid */}
              {dashboard && dashboard.watchlist_cards.length > 0 && (
                <div>
                  <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-3">Watchlist Ratings</p>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    {dashboard.watchlist_cards.map((card) => {
                      const saHighlights = dashboard.sa_highlights as typeof dashboard.sa_highlights & {
                        watchlist_ratings?: Record<string, string>;
                        watchlist_thesis_updates?: Record<string, string[]>;
                      };
                      const rating = saHighlights?.watchlist_ratings?.[card.symbol] ?? card.sa_rating ?? "hold";
                      const updates = saHighlights?.watchlist_thesis_updates?.[card.symbol];
                      return (
                        <div key={card.symbol} className="bg-[#0A0A0B] rounded p-3 border border-[#1E1E24]">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-[#F1F5F9] font-bold text-sm">{card.symbol}</span>
                            <RatingBadge rating={rating} />
                          </div>
                          {updates && updates.length > 0 && (
                            <ul className="space-y-1 mt-1">
                              {updates.slice(0, 2).map((b, i) => (
                                <li key={i} className="text-[#94A3B8] text-xs flex gap-1.5">
                                  <span className="text-[#FF6B00] shrink-0">▸</span>
                                  <span>{b}</span>
                                </li>
                              ))}
                            </ul>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Strong buy picks */}
              {sa.strong_buy_picks.length > 0 && (
                <div>
                  <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-3">Strong Buy Picks</p>
                  <div className="space-y-2">
                    {sa.strong_buy_picks.map((pick, i) => (
                      <div key={i} className="flex items-start gap-3 bg-green-900/10 border border-green-500/20 rounded p-3">
                        <span className="text-green-400 font-bold text-sm w-14 shrink-0">{pick.symbol}</span>
                        <p className="text-[#F1F5F9] text-sm">{pick.rationale}</p>
                        <span className="text-[#94A3B8] text-xs ml-auto shrink-0">{pick.analyst}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* New candidates */}
              {sa.new_candidates.length > 0 && (
                <div>
                  <p className="text-[#94A3B8] text-xs uppercase tracking-widest mb-3">New Candidates to Watch</p>
                  <div className="space-y-2">
                    {sa.new_candidates.map((c, i) => (
                      <div key={i} className="flex items-start gap-3 bg-[#0A0A0B] border border-[#1E1E24] rounded p-3">
                        <span className="text-[#3B82F6] font-bold text-sm w-14 shrink-0">{c.symbol}</span>
                        <p className="text-[#94A3B8] text-sm">{c.thesis}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {!sa?.analyst_consensus && (
            <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-6 text-center">
              <p className="text-[#94A3B8] text-sm">
                No analysis available yet. Run analysis from the Dashboard to generate Deep Value insights.
              </p>
            </div>
          )}

          {/* ── SA News Feed ──────────────────────────────────────────────── */}
          <div>
            <h2 className="text-[#F1F5F9] font-bold text-base mb-4">SA Market News Feed</h2>

            {/* Tabs */}
            <div className="flex gap-1 border-b border-[#1E1E24] mb-4">
              {([
                { id: "analysis", label: "Deep Value Analysis" },
                { id: "watchlist", label: `Watchlist News (${watchlistItems.length})` },
                { id: "all", label: `All SA News (${allItems.length})` },
              ] as const).map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => { setActiveTab(tab.id); setShowAll(false); }}
                  className={`px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px ${
                    activeTab === tab.id
                      ? "border-[#FF6B00] text-[#F1F5F9]"
                      : "border-transparent text-[#94A3B8] hover:text-[#F1F5F9]"
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            {activeTab === "analysis" && (
              <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-6">
                <p className="text-[#94A3B8] text-sm">
                  The Deep Value Analysis panel above shows the LLM-synthesised output from the latest SA market
                  news. Switch to <strong className="text-[#F1F5F9]">All SA News</strong> or{" "}
                  <strong className="text-[#F1F5F9]">Watchlist News</strong> to browse the raw articles.
                </p>
                {saNews && (
                  <div className="mt-4 grid grid-cols-2 sm:grid-cols-3 gap-3">
                    <div className="bg-[#0A0A0B] rounded p-3 text-center">
                      <p className="text-[#F1F5F9] font-bold text-xl">{allItems.length}</p>
                      <p className="text-[#94A3B8] text-xs mt-0.5">SA News Items (30d)</p>
                    </div>
                    <div className="bg-[#0A0A0B] rounded p-3 text-center">
                      <p className="text-[#F1F5F9] font-bold text-xl">{watchlistItems.length}</p>
                      <p className="text-[#94A3B8] text-xs mt-0.5">Watchlist Mentions</p>
                    </div>
                    <div className="bg-[#0A0A0B] rounded p-3 text-center">
                      <p className="text-[#F1F5F9] font-bold text-xl">
                        {[...new Set(allItems.flatMap((i) => i.tickers))].length}
                      </p>
                      <p className="text-[#94A3B8] text-xs mt-0.5">Unique Tickers</p>
                    </div>
                  </div>
                )}
              </div>
            )}

            {(activeTab === "watchlist" || activeTab === "all") && (
              <div className="space-y-3">
                {displayItems.length === 0 ? (
                  <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
                    <p className="text-[#94A3B8] text-sm">
                      {activeTab === "watchlist"
                        ? "No SA news mentioning your watchlist stocks in the last 30 days."
                        : "No SA news available. Check that the backend is running."}
                    </p>
                  </div>
                ) : (
                  <>
                    {visibleItems.map((item) => (
                      <SANewsCard key={item.id} item={item} />
                    ))}
                    {displayItems.length > 10 && !showAll && (
                      <button
                        onClick={() => setShowAll(true)}
                        className="text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
                      >
                        Show {displayItems.length - 10} more →
                      </button>
                    )}
                  </>
                )}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
