// API client for Growth Stock Intelligence backend

import type {
  DashboardResponse,
  StockAnalysisResponse,
  SchedulerStatus,
  SSEEvent,
  WatchlistCard,
  NewsResponse,
  LiveMarketResponse,
  SANewsResponse,
} from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ---------------------------------------------------------------------------
// Generic fetch wrapper
// ---------------------------------------------------------------------------

async function apiFetch<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE}${path}`;
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const errorText = await response.text().catch(() => "Unknown error");
    throw new Error(`API error ${response.status}: ${errorText}`);
  }

  return response.json() as Promise<T>;
}

// ---------------------------------------------------------------------------
// Health
// ---------------------------------------------------------------------------

export async function fetchHealth(): Promise<{
  status: string;
  timestamp: string;
  has_latest_state: boolean;
}> {
  return apiFetch("/api/health");
}

// ---------------------------------------------------------------------------
// Analysis endpoints
// ---------------------------------------------------------------------------

/**
 * Run full watchlist analysis.
 * Returns an EventSource for SSE streaming.
 * onEvent is called for each SSE event.
 * onComplete is called when analysis finishes.
 * onError is called on error.
 */
export function runFullAnalysis(
  onEvent: (event: SSEEvent) => void,
  onComplete: (reportId: string) => void,
  onError: (message: string) => void
): () => void {
  // POST to trigger, then listen for SSE via EventSource workaround
  // Since EventSource only supports GET, we use fetch for POST + manual SSE parsing
  const abortController = new AbortController();

  const run = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: abortController.signal,
      });

      if (!response.ok || !response.body) {
        onError(`HTTP ${response.status}`);
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = line.slice(6).trim();
            if (!data || data === "[DONE]") continue;
            try {
              const event: SSEEvent = JSON.parse(data);
              onEvent(event);
              if (event.event === "complete" && event.report_id) {
                onComplete(event.report_id);
              }
              if (event.event === "error") {
                onError(event.message || "Unknown error");
              }
            } catch {
              // skip malformed lines
            }
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof Error && err.name !== "AbortError") {
        onError(err.message);
      }
    }
  };

  run();

  // Return cleanup function
  return () => abortController.abort();
}

/**
 * Run single-stock analysis via SSE.
 */
export function runSingleAnalysis(
  symbol: string,
  onEvent: (event: SSEEvent) => void,
  onComplete: (reportId: string) => void,
  onError: (message: string) => void
): () => void {
  const abortController = new AbortController();

  const run = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/analyze/${symbol}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: abortController.signal,
      });

      if (!response.ok || !response.body) {
        onError(`HTTP ${response.status}`);
        return;
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = line.slice(6).trim();
            if (!data || data === "[DONE]") continue;
            try {
              const event: SSEEvent = JSON.parse(data);
              onEvent(event);
              if (event.event === "complete" && event.report_id) {
                onComplete(event.report_id);
              }
              if (event.event === "error") {
                onError(event.message || "Unknown error");
              }
            } catch {
              // skip malformed lines
            }
          }
        }
      }
    } catch (err: unknown) {
      if (err instanceof Error && err.name !== "AbortError") {
        onError(err.message);
      }
    }
  };

  run();
  return () => abortController.abort();
}

// ---------------------------------------------------------------------------
// Report
// ---------------------------------------------------------------------------

export async function fetchLatestReport(): Promise<{
  report_id: string;
  generated_at: string | null;
  markdown: string;
  watchlist: string[];
  error_count: number;
}> {
  return apiFetch("/api/report/latest");
}

// ---------------------------------------------------------------------------
// Stock analysis
// ---------------------------------------------------------------------------

export async function fetchStockAnalysis(
  symbol: string
): Promise<StockAnalysisResponse> {
  return apiFetch(`/api/stock/${symbol}`);
}

// ---------------------------------------------------------------------------
// Dashboard
// ---------------------------------------------------------------------------

export async function fetchDashboard(): Promise<DashboardResponse> {
  return apiFetch("/api/dashboard");
}

// ---------------------------------------------------------------------------
// Watchlist
// ---------------------------------------------------------------------------

export interface WatchlistEntry {
  symbol: string;
  company: string;
  sector: string;
  thesis_one_liner: string;
}

export interface WatchlistConfig {
  watchlist: WatchlistEntry[];
  trusted_analysts: Array<{ id: string; name: string }>;
  settings: {
    weekly_run_day: string;
    weekly_run_time: string;
    weekly_run_timezone: string;
    sa_lookback_days: number;
    sa_include_buy_ratings: boolean;
    technical_daily_bars: number;
  };
}

export async function fetchWatchlistConfig(): Promise<WatchlistConfig> {
  return apiFetch("/api/watchlist");
}

export async function updateWatchlist(
  data: Partial<WatchlistConfig>
): Promise<{ status: string; message: string }> {
  return apiFetch("/api/watchlist", {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

// ---------------------------------------------------------------------------
// Scheduler
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// News
// ---------------------------------------------------------------------------

export async function fetchNews(): Promise<NewsResponse> {
  return apiFetch("/api/news");
}

// ---------------------------------------------------------------------------
// Seeking Alpha news
// ---------------------------------------------------------------------------

export async function fetchSANews(): Promise<SANewsResponse> {
  return apiFetch("/api/sa-news");
}

// ---------------------------------------------------------------------------
// Live market data
// ---------------------------------------------------------------------------

export async function fetchLiveMarket(): Promise<LiveMarketResponse> {
  return apiFetch("/api/market");
}

// ---------------------------------------------------------------------------
// Scheduler
// ---------------------------------------------------------------------------

export async function fetchSchedulerStatus(): Promise<SchedulerStatus> {
  return apiFetch("/api/scheduler/status");
}

export async function triggerScheduler(): Promise<{
  status: string;
  message: string;
}> {
  return apiFetch("/api/scheduler/trigger", { method: "POST" });
}
