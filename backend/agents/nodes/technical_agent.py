"""
Technical Agent — compute technical indicators and analyse chart patterns per stock.
"""
from __future__ import annotations

import json
import os

import pandas as pd
from tools.llm_utils import call_claude_json
from loguru import logger

from core.observability import traceable

from models.state import AnalysisState, TechnicalOutput
from tools.technical_calculator import (
    compute_indicators,
    compute_fibonacci_levels,
    compute_support_resistance,
    compute_trend_channel,
    determine_trend,
    get_series,
    get_rsi_series,
    get_macd_series,
    get_bb_series,
    get_ema_alignment,
)
from tools.yfinance_tools import get_price_history, get_52w_range


TECHNICAL_JSON_SCHEMA = {
    "name": "TechnicalOutput",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "symbol": {"type": "string"},
            "primary_trend": {"type": "string"},
            "monthly_trend": {"type": "string"},
            "weekly_trend": {"type": "string"},
            "daily_trend": {"type": "string"},
            "price_vs_52w_pct": {"type": "number"},
            "key_support_levels": {"type": "array", "items": {"type": "number"}},
            "key_resistance_levels": {"type": "array", "items": {"type": "number"}},
            "fib_levels": {"type": "object", "additionalProperties": {"type": "number"}},
            "ema_alignment": {"type": "string"},
            "rsi": {"type": "number"},
            "rsi_context": {"type": "string"},
            "macd_context": {"type": "string"},
            "volume_context": {"type": "string"},
            "pattern_detected": {"type": "string"},
            "pattern_description": {"type": "string"},
            "entry_zone_low": {"type": "number"},
            "entry_zone_high": {"type": "number"},
            "stop_loss_level": {"type": "number"},
            "stop_loss_rationale": {"type": "string"},
            "chart_narrative": {"type": "string"},
            "close_series": {"type": "array", "items": {"type": "number"}},
            "volume_series": {"type": "array", "items": {"type": "number"}},
            "ema20_series": {"type": "array", "items": {"type": "number"}},
            "ema50_series": {"type": "array", "items": {"type": "number"}},
            "ema200_series": {"type": "array", "items": {"type": "number"}},
            "bb_upper_series": {"type": "array", "items": {"type": "number"}},
            "bb_lower_series": {"type": "array", "items": {"type": "number"}},
            "rsi_series": {"type": "array", "items": {"type": "number"}},
            "macd_series": {"type": "array", "items": {"type": "number"}},
            "macd_signal_series": {"type": "array", "items": {"type": "number"}},
            "date_labels": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "symbol", "primary_trend", "monthly_trend", "weekly_trend", "daily_trend",
            "price_vs_52w_pct", "key_support_levels", "key_resistance_levels", "fib_levels",
            "ema_alignment", "rsi", "rsi_context", "macd_context", "volume_context",
            "pattern_detected", "pattern_description", "entry_zone_low", "entry_zone_high",
            "stop_loss_level", "stop_loss_rationale", "chart_narrative",
            "close_series", "volume_series", "ema20_series", "ema50_series", "ema200_series",
            "bb_upper_series", "bb_lower_series", "rsi_series", "macd_series",
            "macd_signal_series", "date_labels",
        ],
        "additionalProperties": False,
    },
}

BARS = 60  # number of bars for chart series


def _analyse_single_stock(symbol: str, state: AnalysisState) -> TechnicalOutput:
    logger.info(f"[TechnicalAgent] Analysing {symbol}")

    # Fetch multi-timeframe data
    daily_df_raw = get_price_history(symbol, period="6mo", interval="1d")
    weekly_df_raw = get_price_history(symbol, period="2y", interval="1wk")
    monthly_df_raw = get_price_history(symbol, period="5y", interval="1mo")

    if daily_df_raw.empty:
        raise ValueError(f"No daily price data for {symbol}")

    # Compute indicators on each timeframe
    daily_df = compute_indicators(daily_df_raw)
    weekly_df = compute_indicators(weekly_df_raw) if not weekly_df_raw.empty else weekly_df_raw
    monthly_df = compute_indicators(monthly_df_raw) if not monthly_df_raw.empty else monthly_df_raw

    # Determine trends
    daily_trend = determine_trend(daily_df, "daily")
    weekly_trend = determine_trend(weekly_df, "weekly") if not weekly_df.empty else "indeterminate"
    monthly_trend = determine_trend(monthly_df, "monthly") if not monthly_df.empty else "indeterminate"

    # Primary trend from weekly
    primary_trend = weekly_trend

    # 52-week range
    range_data = get_52w_range(symbol)
    price_vs_52w = range_data.get("pct_from_52w_high", 0.0)

    # Support / resistance from daily
    sr = compute_support_resistance(daily_df, n_levels=3)
    support_levels = sr.get("support", [])
    resistance_levels = sr.get("resistance", [])

    # Fibonacci levels from daily (dominant move)
    fib = compute_fibonacci_levels(daily_df, lookback=120)

    # EMA alignment
    ema_alignment = get_ema_alignment(daily_df)

    # Current RSI
    rsi_col = None
    for col in daily_df.columns:
        if col.upper().startswith("RSI"):
            rsi_col = col
            break
    current_rsi = float(daily_df[rsi_col].iloc[-1]) if rsi_col and not daily_df[rsi_col].isna().iloc[-1] else 50.0

    # Volume analysis
    current_vol = float(daily_df["Volume"].iloc[-1])
    vol_sma = float(daily_df["Volume_SMA20"].iloc[-1]) if "Volume_SMA20" in daily_df.columns else current_vol
    vol_ratio = current_vol / vol_sma if vol_sma > 0 else 1.0

    # Trend channel
    channel = compute_trend_channel(daily_df.tail(60))

    # Build series data (last 60 bars of daily)
    n = BARS
    daily_tail = daily_df.tail(n)

    close_series = [round(float(v), 2) for v in daily_tail["Close"].fillna(0)]
    volume_series = [round(float(v), 0) for v in daily_tail["Volume"].fillna(0)]
    date_labels = [str(d.date()) if hasattr(d, "date") else str(d) for d in daily_tail.index]

    ema20_series = get_series(daily_df, "EMA_20", n)
    ema50_series = get_series(daily_df, "EMA_50", n)
    ema200_series = get_series(daily_df, "EMA_200", n)

    bb_upper, bb_lower = get_bb_series(daily_df, n)
    rsi_series = get_rsi_series(daily_df, n)
    macd_series, macd_signal = get_macd_series(daily_df, n)

    # Current price
    current_price = close_series[-1] if close_series else 0.0

    # Basic entry zone and stop loss (LLM will refine narrative)
    default_entry_low = round(support_levels[0] * 0.99 if support_levels else current_price * 0.97, 2)
    default_entry_high = round(current_price * 1.02, 2)
    default_stop = round(support_levels[1] * 0.98 if len(support_levels) >= 2 else current_price * 0.92, 2)

    # Prepare LLM context (lean — series data excluded to save tokens)
    llm_context = {
        "symbol": symbol,
        "current_price": current_price,
        "daily_trend": daily_trend,
        "weekly_trend": weekly_trend,
        "monthly_trend": monthly_trend,
        "primary_trend": primary_trend,
        "ema_alignment": ema_alignment,
        "rsi": round(current_rsi, 1),
        "price_vs_52w_high_pct": price_vs_52w,
        "support_levels": support_levels,
        "resistance_levels": resistance_levels,
        "fibonacci_levels": fib,
        "trend_channel": channel,
        "volume_ratio_vs_sma20": round(vol_ratio, 2),
        "macro_environment": state.macro_output.environment if state.macro_output else "unknown",
        "latest_close_prices_5d": close_series[-5:],
        "ema20_last": ema20_series[-1] if ema20_series else 0,
        "ema50_last": ema50_series[-1] if ema50_series else 0,
        "ema200_last": ema200_series[-1] if ema200_series else 0,
        "bb_upper_last": bb_upper[-1] if bb_upper else 0,
        "bb_lower_last": bb_lower[-1] if bb_lower else 0,
        "macd_last": macd_series[-1] if macd_series else 0,
        "macd_signal_last": macd_signal[-1] if macd_signal else 0,
        "default_entry_zone": {"low": default_entry_low, "high": default_entry_high},
        "default_stop_loss": default_stop,
    }

    import datetime as _dt
    system_prompt = (
        "You are a senior technical analyst specialising in growth stocks. "
        "Analyse the technical data and provide precise trading analysis with entry zones, stop losses, and chart narrative. "
        f"Be specific about price levels. Today's date: {_dt.date.today()}.\n\n"
        "You MUST respond with a single valid JSON object only — no markdown, no explanation, no code fences. "
        "Keys required: symbol (string), primary_trend (string), monthly_trend (string), weekly_trend (string), "
        "daily_trend (string), price_vs_52w_pct (number), key_support_levels (array of numbers), "
        "key_resistance_levels (array of numbers), fib_levels (object), ema_alignment (string), "
        "rsi (number), rsi_context (string), macd_context (string), volume_context (string), "
        "pattern_detected (string — use: bull_flag/base/cup_and_handle/ascending_triangle/breakout/consolidation/pullback_to_ema/none), "
        "pattern_description (string), entry_zone_low (number), entry_zone_high (number), "
        "stop_loss_level (number), stop_loss_rationale (string), chart_narrative (string, 4-6 sentences), "
        "close_series (empty array), volume_series (empty array), ema20_series (empty array), "
        "ema50_series (empty array), ema200_series (empty array), bb_upper_series (empty array), "
        "bb_lower_series (empty array), rsi_series (empty array), macd_series (empty array), "
        "macd_signal_series (empty array), date_labels (empty array)."
    )

    user_prompt = (
        f"Technical analysis data for {symbol}:\n\n{json.dumps(llm_context, indent=2)}\n\n"
        "Focus on: rsi_context, macd_context, volume_context, pattern_detected, pattern_description, "
        "entry_zone_low, entry_zone_high, stop_loss_level, stop_loss_rationale, chart_narrative. "
        "Set all series arrays to [] — they will be filled in post-processing. Return JSON only."
    )

    data = call_claude_json(system_prompt, user_prompt, temperature=0.2)

    # Override series data with actual computed values
    data.update({
        "symbol": symbol,
        "price_vs_52w_pct": price_vs_52w,
        "key_support_levels": support_levels,
        "key_resistance_levels": resistance_levels,
        "fib_levels": fib,
        "ema_alignment": ema_alignment,
        "rsi": round(current_rsi, 1),
        "primary_trend": primary_trend,
        "monthly_trend": monthly_trend,
        "weekly_trend": weekly_trend,
        "daily_trend": daily_trend,
        "close_series": close_series,
        "volume_series": volume_series,
        "ema20_series": ema20_series,
        "ema50_series": ema50_series,
        "ema200_series": ema200_series,
        "bb_upper_series": bb_upper,
        "bb_lower_series": bb_lower,
        "rsi_series": rsi_series,
        "macd_series": macd_series,
        "macd_signal_series": macd_signal,
        "date_labels": date_labels,
    })

    # Fill missing entry/stop defaults if LLM didn't provide valid values
    if not data.get("entry_zone_low") or data["entry_zone_low"] == 0:
        data["entry_zone_low"] = default_entry_low
    if not data.get("entry_zone_high") or data["entry_zone_high"] == 0:
        data["entry_zone_high"] = default_entry_high
    if not data.get("stop_loss_level") or data["stop_loss_level"] == 0:
        data["stop_loss_level"] = default_stop

    return TechnicalOutput(**data)


@traceable("TechnicalAgent", tags=["layer2", "technical"])
def technical_node(state: AnalysisState) -> AnalysisState:
    """
    Run technical analysis for all watchlist stocks.
    """
    logger.info(f"[TechnicalAgent] Starting technical analysis for {state.watchlist}")

    technical_outputs = dict(state.technical_outputs)

    for symbol in state.watchlist:
        try:
            output = _analyse_single_stock(symbol, state)
            technical_outputs[symbol] = output
            logger.info(
                f"[TechnicalAgent] {symbol} complete — trend={output.primary_trend}, "
                f"rsi={output.rsi:.1f}, pattern={output.pattern_detected}"
            )
        except Exception as exc:
            msg = f"[TechnicalAgent] Error for {symbol}: {exc}"
            logger.error(msg)
            fallback = TechnicalOutput(
                symbol=symbol,
                primary_trend="indeterminate",
                monthly_trend="indeterminate",
                weekly_trend="indeterminate",
                daily_trend="indeterminate",
                price_vs_52w_pct=0.0,
                key_support_levels=[],
                key_resistance_levels=[],
                fib_levels={},
                ema_alignment="indeterminate",
                rsi=50.0,
                rsi_context="Data unavailable",
                macd_context="Data unavailable",
                volume_context="Data unavailable",
                pattern_detected="none",
                pattern_description="",
                entry_zone_low=0.0,
                entry_zone_high=0.0,
                stop_loss_level=0.0,
                stop_loss_rationale="Data unavailable",
                chart_narrative="Technical data unavailable due to fetch error.",
                close_series=[],
                volume_series=[],
                ema20_series=[],
                ema50_series=[],
                ema200_series=[],
                bb_upper_series=[],
                bb_lower_series=[],
                rsi_series=[],
                macd_series=[],
                macd_signal_series=[],
                date_labels=[],
            )
            technical_outputs[symbol] = fallback
            state = AnalysisState(**{
                **state.model_dump(),
                "error_log": state.error_log + [msg],
            })

    return AnalysisState(**{
        **state.model_dump(),
        "technical_outputs": technical_outputs,
    })
