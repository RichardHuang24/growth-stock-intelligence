from __future__ import annotations
from typing import Annotated, Optional
from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages


class MacroOutput(BaseModel):
    environment: str          # "favourable" | "neutral" | "unfavourable"
    fed_stance: str           # "hawkish" | "neutral" | "dovish"
    rate_direction: str       # "hiking" | "pausing" | "cutting"
    vix_regime: str           # "complacency" | "normal" | "fear"
    yield_curve: str          # "normal" | "flat" | "inverted"
    spy_posture: str          # "above_200ma" | "below_200ma"
    growth_stock_backdrop: str
    key_risks: list[str]
    key_tailwinds: list[str]
    # Live market prices (computed from yfinance, not LLM-generated)
    spy_price: Optional[float] = None
    spy_1d_pct: Optional[float] = None
    spy_1w_pct: Optional[float] = None
    spy_3m_pct: Optional[float] = None
    qqq_price: Optional[float] = None
    qqq_1d_pct: Optional[float] = None
    qqq_1m_pct: Optional[float] = None
    vix_level: Optional[float] = None


class SectorOutput(BaseModel):
    strongest_sectors: list[str]
    weakest_sectors: list[str]
    dominant_themes: list[str]
    watchlist_sector_position: dict[str, str]
    key_catalysts: list[str]
    demand_drivers: list[str]
    new_candidates: list[str]
    sector_narrative: str


class FundamentalOutput(BaseModel):
    symbol: str
    revenue_growth_yoy: float
    revenue_trend: str
    gross_margin_trend: str
    eps_beat_rate_8q: float
    guidance_tone: str
    moat_description: str
    management_signal: str
    valuation_comment: str
    next_earnings_date: str
    next_catalyst: str
    thesis_intact: bool
    thesis_change_reason: str
    fundamental_narrative: str
    key_risks: list[str]


class SAOutput(BaseModel):
    articles_processed: int
    watchlist_ratings: dict[str, str]
    watchlist_thesis_updates: dict[str, list[str]]
    strong_buy_picks: list[dict]
    new_candidates: list[dict]
    rating_changes: list[dict]
    analyst_consensus: str


class TechnicalOutput(BaseModel):
    symbol: str
    primary_trend: str
    monthly_trend: str
    weekly_trend: str
    daily_trend: str
    price_vs_52w_pct: float
    key_support_levels: list[float]
    key_resistance_levels: list[float]
    fib_levels: dict[str, float]
    ema_alignment: str
    rsi: float
    rsi_context: str
    macd_context: str
    volume_context: str
    pattern_detected: str
    pattern_description: str
    entry_zone_low: float
    entry_zone_high: float
    stop_loss_level: float
    stop_loss_rationale: str
    chart_narrative: str
    close_series: list[float]
    volume_series: list[float]
    ema20_series: list[float]
    ema50_series: list[float]
    ema200_series: list[float]
    bb_upper_series: list[float]
    bb_lower_series: list[float]
    rsi_series: list[float]
    macd_series: list[float]
    macd_signal_series: list[float]
    date_labels: list[str]


class SynthesisOutput(BaseModel):
    symbol: str
    company_name: str
    action: str
    conviction: str
    entry_zone: str
    stop_loss: str
    six_month_target: str
    thesis_summary: str
    environment_assessment: str
    fundamental_read: str
    technical_read: str
    action_rationale: str
    bull_conditions: list[str]
    bear_conditions: list[str]
    key_dates: list[str]
    overall_narrative: str


class AnalysisState(BaseModel):
    watchlist: list[str] = []
    mode: str = "full"
    target_symbol: Optional[str] = None
    macro_output: Optional[MacroOutput] = None
    sector_output: Optional[SectorOutput] = None
    fundamental_outputs: dict[str, FundamentalOutput] = {}
    sa_output: Optional[SAOutput] = None
    technical_outputs: dict[str, TechnicalOutput] = {}
    synthesis_outputs: dict[str, SynthesisOutput] = {}
    weekly_report_markdown: str = ""
    error_log: list[str] = []
    messages: Annotated[list, add_messages] = []
