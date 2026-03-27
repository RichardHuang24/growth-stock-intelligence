// TypeScript interfaces matching all Pydantic models exactly

export interface MacroOutput {
  environment: "favourable" | "neutral" | "unfavourable";
  fed_stance: "hawkish" | "neutral" | "dovish";
  rate_direction: "hiking" | "pausing" | "cutting";
  vix_regime: "complacency" | "normal" | "fear";
  yield_curve: "normal" | "flat" | "inverted";
  spy_posture: "above_200ma" | "below_200ma";
  growth_stock_backdrop: string;
  key_risks: string[];
  key_tailwinds: string[];
  // Live market data (computed from yfinance)
  spy_price: number | null;
  spy_1d_pct: number | null;
  spy_1w_pct: number | null;
  spy_3m_pct: number | null;
  qqq_price: number | null;
  qqq_1d_pct: number | null;
  qqq_1m_pct: number | null;
  vix_level: number | null;
}

export interface NewsItem {
  category: string;
  datetime: number;
  headline: string;
  id: number;
  image: string;
  related: string;
  source: string;
  summary: string;
  url: string;
}

export interface NewsResponse {
  fetched_at: string;
  general: NewsItem[];
  technology: NewsItem[];
}

export interface SANewsItem {
  id: string;
  title: string;
  publish_on: string;
  tickers: string[];
  content: string;
  image_url: string;
  is_watchlist_relevant?: boolean;
  watchlist_tickers?: string[];
}

export interface SANewsResponse {
  fetched_at: string;
  count: number;
  items: SANewsItem[];
}

export interface LiveMarketResponse {
  fetched_at: string;
  spy: { price: number | null; change_1d_pct: number | null };
  qqq: { price: number | null; change_1d_pct: number | null };
  ndx: { level: number | null; change_1d_pct: number | null };
  vix: { level: number | null };
}

export interface SectorOutput {
  strongest_sectors: string[];
  weakest_sectors: string[];
  dominant_themes: string[];
  watchlist_sector_position: Record<string, string>;
  key_catalysts: string[];
  demand_drivers: string[];
  new_candidates: string[];
  sector_narrative: string;
}

export interface FundamentalOutput {
  symbol: string;
  revenue_growth_yoy: number;
  revenue_trend: string;
  gross_margin_trend: string;
  eps_beat_rate_8q: number;
  guidance_tone: string;
  moat_description: string;
  management_signal: string;
  valuation_comment: string;
  next_earnings_date: string;
  next_catalyst: string;
  thesis_intact: boolean;
  thesis_change_reason: string;
  fundamental_narrative: string;
  key_risks: string[];
}

export interface SAOutput {
  articles_processed: number;
  watchlist_ratings: Record<string, string>;
  watchlist_thesis_updates: Record<string, string[]>;
  strong_buy_picks: Array<{
    symbol: string;
    analyst: string;
    rationale: string;
  }>;
  new_candidates: Array<{
    symbol: string;
    thesis: string;
    source_article: string;
  }>;
  rating_changes: Array<{
    symbol: string;
    from_rating: string;
    to_rating: string;
    reason: string;
  }>;
  analyst_consensus: string;
}

export interface TechnicalOutput {
  symbol: string;
  primary_trend: string;
  monthly_trend: string;
  weekly_trend: string;
  daily_trend: string;
  price_vs_52w_pct: number;
  key_support_levels: number[];
  key_resistance_levels: number[];
  fib_levels: Record<string, number>;
  ema_alignment: string;
  rsi: number;
  rsi_context: string;
  macd_context: string;
  volume_context: string;
  pattern_detected: string;
  pattern_description: string;
  entry_zone_low: number;
  entry_zone_high: number;
  stop_loss_level: number;
  stop_loss_rationale: string;
  chart_narrative: string;
  close_series: number[];
  volume_series: number[];
  ema20_series: number[];
  ema50_series: number[];
  ema200_series: number[];
  bb_upper_series: number[];
  bb_lower_series: number[];
  rsi_series: number[];
  macd_series: number[];
  macd_signal_series: number[];
  date_labels: string[];
}

export interface SynthesisOutput {
  symbol: string;
  company_name: string;
  action: "INITIATE" | "ADD" | "HOLD" | "WAIT" | "REDUCE" | "EXIT";
  conviction: "high" | "medium" | "low";
  entry_zone: string;
  stop_loss: string;
  six_month_target: string;
  thesis_summary: string;
  environment_assessment: string;
  fundamental_read: string;
  technical_read: string;
  action_rationale: string;
  bull_conditions: string[];
  bear_conditions: string[];
  key_dates: string[];
  overall_narrative: string;
}

export interface AnalysisState {
  watchlist: string[];
  mode: string;
  target_symbol: string | null;
  macro_output: MacroOutput | null;
  sector_output: SectorOutput | null;
  fundamental_outputs: Record<string, FundamentalOutput>;
  sa_output: SAOutput | null;
  technical_outputs: Record<string, TechnicalOutput>;
  synthesis_outputs: Record<string, SynthesisOutput>;
  weekly_report_markdown: string;
  error_log: string[];
}

// API response types

export interface WatchlistCard {
  symbol: string;
  company_name: string;
  action: SynthesisOutput["action"];
  conviction: SynthesisOutput["conviction"];
  entry_zone: string;
  stop_loss: string;
  six_month_target: string;
  thesis_summary: string;
  current_price: number | null;
  primary_trend: string;
  rsi: number | null;
  sa_rating: string | null;
}

export interface DashboardResponse {
  generated_at: string | null;
  macro: MacroOutput | null;
  sector: SectorOutput | null;
  sa_highlights: {
    analyst_consensus: string;
    strong_buy_picks: SAOutput["strong_buy_picks"];
    new_candidates: SAOutput["new_candidates"];
    rating_changes: SAOutput["rating_changes"];
    watchlist_ratings: Record<string, string>;
    watchlist_thesis_updates: Record<string, string[]>;
  };
  watchlist_cards: WatchlistCard[];
}

export interface StockAnalysisResponse {
  symbol: string;
  generated_at: string | null;
  synthesis: SynthesisOutput | null;
  fundamental: FundamentalOutput | null;
  technical: TechnicalOutput | null;
  macro_environment: string | null;
  errors: string[];
}

export interface SchedulerStatus {
  scheduler_running: boolean;
  next_run_time: string | null;
  last_run_time: string | null;
}

export interface SSEEvent {
  event: "start" | "agent_complete" | "complete" | "error";
  agent?: string;
  status?: string;
  report_id?: string;
  run_id?: string;
  mode?: string;
  message?: string;
}
