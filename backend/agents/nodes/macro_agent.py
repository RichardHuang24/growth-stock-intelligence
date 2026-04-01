"""
Macro Agent — analyse macroeconomic environment for growth stocks.
"""
from __future__ import annotations

import json
import os

from tools.llm_utils import call_claude_json
from loguru import logger

from core.observability import traceable
from models.state import AnalysisState, MacroOutput
from tools.fred_tools import get_macro_snapshot
from tools.finnhub_tools import get_economic_calendar, get_industry_news
from tools.yfinance_tools import get_price_history, get_sector_etf_performance


MACRO_JSON_SCHEMA = {
    "name": "MacroOutput",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "environment": {
                "type": "string",
                "enum": ["favourable", "neutral", "unfavourable"],
                "description": "Overall macro environment for growth stocks",
            },
            "fed_stance": {
                "type": "string",
                "enum": ["hawkish", "neutral", "dovish"],
            },
            "rate_direction": {
                "type": "string",
                "enum": ["hiking", "pausing", "cutting"],
            },
            "vix_regime": {
                "type": "string",
                "enum": ["complacency", "normal", "fear"],
                "description": "complacency < 15, normal 15-25, fear > 25",
            },
            "yield_curve": {
                "type": "string",
                "enum": ["normal", "flat", "inverted"],
                "description": "Based on 10Y-2Y spread",
            },
            "spy_posture": {
                "type": "string",
                "enum": ["above_200ma", "below_200ma"],
            },
            "growth_stock_backdrop": {
                "type": "string",
                "description": "One paragraph summarising the backdrop for growth stocks right now",
            },
            "key_risks": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Top 3-5 macro risks for growth stocks",
            },
            "key_tailwinds": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Top 3-5 macro tailwinds for growth stocks",
            },
        },
        "required": [
            "environment",
            "fed_stance",
            "rate_direction",
            "vix_regime",
            "yield_curve",
            "spy_posture",
            "growth_stock_backdrop",
            "key_risks",
            "key_tailwinds",
        ],
        "additionalProperties": False,
    },
}



@traceable("MacroAgent", tags=["layer1", "macro"])
def macro_node(state: AnalysisState) -> AnalysisState:
    """
    Fetch macro data and call GPT-4o to produce a MacroOutput.
    """
    logger.info("[MacroAgent] Starting macro analysis")

    try:
        # --- Data gathering ---
        fred_data = get_macro_snapshot()
        logger.info("[MacroAgent] FRED data fetched")

        # Fetch index prices
        spy_df = get_price_history("SPY", period="1y", interval="1d")
        vix_df = get_price_history("^VIX", period="5d", interval="1d")
        qqq_df = get_price_history("QQQ", period="3mo", interval="1d")
        tlt_df = get_price_history("TLT", period="3mo", interval="1d")
        gspc_df = get_price_history("^GSPC", period="5d", interval="1d")

        # SPY vs 200MA
        spy_current = float(spy_df["Close"].iloc[-1]) if not spy_df.empty else None
        spy_200ma = float(spy_df["Close"].rolling(200).mean().iloc[-1]) if len(spy_df) >= 200 else None
        spy_posture = "above_200ma" if (spy_current and spy_200ma and spy_current > spy_200ma) else "below_200ma"

        # VIX
        vix_current = float(vix_df["Close"].iloc[-1]) if not vix_df.empty else None
        if vix_current is not None:
            if vix_current < 15:
                vix_regime_label = "complacency"
            elif vix_current < 25:
                vix_regime_label = "normal"
            else:
                vix_regime_label = "fear"
        else:
            vix_regime_label = "normal"

        # SPY performance
        spy_1d = spy_1w = spy_3m = None
        if not spy_df.empty and len(spy_df) >= 2:
            spy_1d = round((float(spy_df["Close"].iloc[-1]) - float(spy_df["Close"].iloc[-2])) / float(spy_df["Close"].iloc[-2]) * 100, 2)
        if not spy_df.empty and len(spy_df) >= 5:
            spy_1w = round((float(spy_df["Close"].iloc[-1]) - float(spy_df["Close"].iloc[-5])) / float(spy_df["Close"].iloc[-5]) * 100, 2)
        if not spy_df.empty and len(spy_df) >= 63:
            spy_3m = round((float(spy_df["Close"].iloc[-1]) - float(spy_df["Close"].iloc[-63])) / float(spy_df["Close"].iloc[-63]) * 100, 2)

        # QQQ performance
        qqq_current = float(qqq_df["Close"].iloc[-1]) if not qqq_df.empty else None
        qqq_1d = qqq_1m = None
        if not qqq_df.empty and len(qqq_df) >= 2:
            qqq_1d = round((float(qqq_df["Close"].iloc[-1]) - float(qqq_df["Close"].iloc[-2])) / float(qqq_df["Close"].iloc[-2]) * 100, 2)
        if not qqq_df.empty and len(qqq_df) >= 21:
            qqq_1m = round((float(qqq_df["Close"].iloc[-1]) - float(qqq_df["Close"].iloc[-21])) / float(qqq_df["Close"].iloc[-21]) * 100, 2)

        # Economic calendar
        econ_calendar = get_economic_calendar()[:10]

        # General market news
        market_news = get_industry_news("general")[:5]
        news_headlines = [n.get("headline", "") for n in market_news if n.get("headline")]

        # Build prompt context
        context = {
            "fred_macro": {
                "fed_funds_rate": fred_data.get("fed_funds_rate"),
                "yield_spread_10y_2y": fred_data.get("yield_spread_10y_2y"),
                "cpi_yoy_approx": fred_data.get("cpi_yoy_approx"),
                "unemployment_rate": fred_data.get("unemployment_rate"),
                "treasury_10y": fred_data.get("treasury_10y"),
                "treasury_2y": fred_data.get("treasury_2y"),
                "fed_funds_history_6m": fred_data.get("fed_funds_history", [])[:6],
            },
            "market_data": {
                "spy_current_price": spy_current,
                "spy_200ma": spy_200ma,
                "spy_posture": spy_posture,
                "spy_1d_pct": spy_1d,
                "spy_1w_pct": spy_1w,
                "spy_3m_pct": spy_3m,
                "qqq_current_price": qqq_current,
                "qqq_1d_pct": qqq_1d,
                "qqq_1m_pct": qqq_1m,
                "vix": vix_current,
                "vix_regime": vix_regime_label,
            },
            "upcoming_economic_events": econ_calendar[:5],
            "recent_market_news": news_headlines[:5],
        }

        # --- LLM call ---
        import datetime as _dt
        system_prompt = (
            "You are a senior macro strategist specialising in growth equity investing. "
            "Analyse the provided economic data and produce a structured assessment of the "
            f"macroeconomic environment. Be specific and data-driven. Today's date: {_dt.date.today()}.\n\n"
            "You MUST respond with a single valid JSON object only — no markdown, no explanation, "
            "no code fences. The JSON must have exactly these keys: "
            "environment (one of: favourable|neutral|unfavourable), "
            "fed_stance (hawkish|neutral|dovish), "
            "rate_direction (hiking|pausing|cutting), "
            "vix_regime (complacency|normal|fear), "
            "yield_curve (normal|flat|inverted), "
            "spy_posture (above_200ma|below_200ma), "
            "growth_stock_backdrop (string, 3-5 sentences), "
            "key_risks (array of strings), "
            "key_tailwinds (array of strings)."
        )

        user_prompt = (
            f"Here is the current macro data:\n\n{json.dumps(context, indent=2)}\n\n"
            "Assess the macro environment for growth stocks. Return JSON only."
        )

        data = call_claude_json(system_prompt, user_prompt, temperature=0.2)
        # Inject live market data (computed from yfinance, not LLM output)
        data["spy_price"] = round(spy_current, 2) if spy_current else None
        data["spy_1d_pct"] = spy_1d
        data["spy_1w_pct"] = spy_1w
        data["spy_3m_pct"] = spy_3m
        data["qqq_price"] = round(qqq_current, 2) if qqq_current else None
        data["qqq_1d_pct"] = qqq_1d
        data["qqq_1m_pct"] = qqq_1m
        data["vix_level"] = round(vix_current, 2) if vix_current else None
        macro_output = MacroOutput(**data)
        logger.info(f"[MacroAgent] Complete — environment={macro_output.environment}, SPY={macro_output.spy_price} ({macro_output.spy_1d_pct}%), QQQ={macro_output.qqq_price}")

        return AnalysisState(**{**state.model_dump(), "macro_output": macro_output})

    except Exception as exc:
        msg = f"[MacroAgent] Error: {exc}"
        logger.error(msg)
        # Return partial state with error logged and a default macro output
        fallback = MacroOutput(
            environment="neutral",
            fed_stance="neutral",
            rate_direction="pausing",
            vix_regime="normal",
            yield_curve="flat",
            spy_posture="above_200ma",
            growth_stock_backdrop="Macro data unavailable — analysis running with fallback assumptions.",
            key_risks=["Data fetch error"],
            key_tailwinds=[],
        )
        return AnalysisState(**{
            **state.model_dump(),
            "macro_output": fallback,
            "error_log": state.error_log + [msg],
        })
