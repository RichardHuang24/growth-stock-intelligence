"use client";

import { useEffect, useState } from "react";
import { fetchNews } from "@/lib/api";
import type { NewsItem, NewsResponse } from "@/lib/types";

function formatTime(unix: number): string {
  return new Date(unix * 1000).toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    hour12: true,
  });
}

function NewsCard({ item }: { item: NewsItem }) {
  return (
    <a
      href={item.url}
      target="_blank"
      rel="noopener noreferrer"
      className="block bg-[#111114] border border-[#1E1E24] rounded-[6px] p-4 hover:border-[#3B82F6]/40 transition-colors group"
    >
      <div className="flex items-start gap-3">
        {item.image && (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={item.image}
            alt=""
            className="w-16 h-16 object-cover rounded shrink-0 opacity-80 group-hover:opacity-100 transition-opacity"
            onError={(e) => {
              (e.target as HTMLImageElement).style.display = "none";
            }}
          />
        )}
        <div className="flex-1 min-w-0">
          <p className="text-[#F1F5F9] text-sm font-medium leading-snug group-hover:text-[#3B82F6] transition-colors line-clamp-2">
            {item.headline}
          </p>
          {item.summary && (
            <p className="text-[#94A3B8] text-xs leading-relaxed mt-1 line-clamp-2">
              {item.summary}
            </p>
          )}
          <div className="flex items-center gap-3 mt-2">
            <span className="text-[#94A3B8] text-xs">{item.source}</span>
            <span className="text-[#1E1E24]">·</span>
            <span className="text-[#94A3B8] text-xs">{formatTime(item.datetime)}</span>
            {item.related && (
              <>
                <span className="text-[#1E1E24]">·</span>
                <span className="text-[#3B82F6] text-xs font-medium">{item.related}</span>
              </>
            )}
          </div>
        </div>
      </div>
    </a>
  );
}

function NewsSection({
  title,
  items,
  color,
}: {
  title: string;
  items: NewsItem[];
  color: string;
}) {
  const [showAll, setShowAll] = useState(false);
  const visible = showAll ? items : items.slice(0, 8);

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className={`text-base font-bold ${color} flex items-center gap-2`}>
          <span className="w-1.5 h-4 rounded-full bg-current inline-block" />
          {title}
        </h2>
        <span className="text-[#94A3B8] text-xs">{items.length} articles</span>
      </div>
      <div className="space-y-3">
        {visible.map((item) => (
          <NewsCard key={item.id} item={item} />
        ))}
      </div>
      {items.length > 8 && !showAll && (
        <button
          onClick={() => setShowAll(true)}
          className="mt-4 text-[#94A3B8] text-sm hover:text-[#F1F5F9] transition-colors"
        >
          Show {items.length - 8} more →
        </button>
      )}
    </div>
  );
}

export default function NewsPage() {
  const [news, setNews] = useState<NewsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"general" | "technology">("general");

  useEffect(() => {
    fetchNews()
      .then(setNews)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load news")
      )
      .finally(() => setLoading(false));
  }, []);

  const refresh = () => {
    setLoading(true);
    setError(null);
    fetchNews()
      .then(setNews)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load news")
      )
      .finally(() => setLoading(false));
  };

  return (
    <div className="pt-8 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-[#F1F5F9] text-2xl font-bold">Market News</h1>
          {news?.fetched_at && (
            <p className="text-[#94A3B8] text-sm mt-1">
              Updated{" "}
              {new Date(news.fetched_at).toLocaleString("en-US", {
                dateStyle: "medium",
                timeStyle: "short",
              })}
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

      {/* Tabs */}
      <div className="flex gap-1 border-b border-[#1E1E24]">
        {(["general", "technology"] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px ${
              activeTab === tab
                ? "border-[#3B82F6] text-[#F1F5F9]"
                : "border-transparent text-[#94A3B8] hover:text-[#F1F5F9]"
            }`}
          >
            {tab === "general" ? "World & Market" : "Tech & Innovation"}
          </button>
        ))}
      </div>

      {/* Content */}
      {loading && (
        <div className="py-16 text-center">
          <p className="text-[#94A3B8] animate-pulse">Fetching latest news…</p>
        </div>
      )}

      {error && (
        <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
          <p className="text-[#94A3B8] text-sm">{error}</p>
          <p className="text-[#94A3B8] text-xs mt-2">
            Make sure the backend is running and the Finnhub API key is set.
          </p>
        </div>
      )}

      {news && !loading && (
        <>
          {activeTab === "general" && news.general.length > 0 && (
            <NewsSection
              title="World & Market News"
              items={news.general}
              color="text-[#F1F5F9]"
            />
          )}
          {activeTab === "technology" && news.technology.length > 0 && (
            <NewsSection
              title="Tech & Innovation News"
              items={news.technology}
              color="text-[#3B82F6]"
            />
          )}
          {((activeTab === "general" && news.general.length === 0) ||
            (activeTab === "technology" && news.technology.length === 0)) && (
            <div className="bg-[#111114] border border-[#1E1E24] rounded-[6px] p-8 text-center">
              <p className="text-[#94A3B8] text-sm">No news articles available.</p>
            </div>
          )}
        </>
      )}
    </div>
  );
}
