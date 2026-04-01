"""
Fundamental Agent — analyse per-stock fundamentals for the watchlist.
"""
from __future__ import annotations

import json
import os

from tools.llm_utils import call_claude_json
from loguru import logger

from core.observability import traceable

from models.state import AnalysisState, FundamentalOutput
from tools.yfinance_tools import get_fundamentals, get_quarterly_financials
from tools.finnhub_tools import get_eps_surprise, get_earnings_calendar, get_price_target
from tools.sec_tools import get_latest_filing_summary


FUNDAMENTAL_JSON_SCHEMA = {
    "name": "FundamentalOutput",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "symbol": {"type": "string"},
            "revenue_growth_yoy": {
                "type": "number",
                "description": "YoY revenue growth as decimal (e.g. 0.22 = 22%)",
            },
            "revenue_trend": {
                "type": "string",
                "description": "accelerating | decelerating | stable | declining",
            },
            "gross_margin_trend": {
                "type": "string",
                "description": "expanding | stable | compressing",
            },
            "eps_beat_rate_8q": {
                "type": "number",
                "description": "Fraction of last 8 quarters where EPS beat estimate (0.0-1.0)",
            },
            "guidance_tone": {
                "type": "string",
                "description": "raised | maintained | lowered | no_guidance",
            },
            "moat_description": {
                "type": "string",
                "description": "Brief description of competitive moat",
            },
            "management_signal": {
                "type": "string",
                "description": "confident | cautious | mixed",
            },
            "valuation_comment": {
                "type": "string",
                "description": "Assessment of current valuation (1-2 sentences)",
            },
            "next_earnings_date": {"type": "string"},
            "next_catalyst": {
                "type": "string",
                "description": "Most important upcoming catalyst",
            },
            "thesis_intact": {
                "type": "boolean",
                "description": "Is the original investment thesis still intact?",
            },
            "thesis_change_reason": {
                "type": "string",
                "description": "If thesis changed, explain why. Empty string if intact.",
            },
            "fundamental_narrative": {
                "type": "string",
                "description": "2-3 sentence fundamental summary paragraph",
            },
            "key_risks": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Top 3-4 fundamental risks",
            },
        },
        "required": [
            "symbol",
            "revenue_growth_yoy",
            "revenue_trend",
            "gross_margin_trend",
            "eps_beat_rate_8q",
            "guidance_tone",
            "moat_description",
            "management_signal",
            "valuation_comment",
            "next_earnings_date",
            "next_catalyst",
            "thesis_intact",
            "thesis_change_reason",
            "fundamental_narrative",
            "key_risks",
        ],
        "additionalProperties": False,
    },
}


def _analyse_single_stock(symbol: str, state: AnalysisState) -> FundamentalOutput:
    """Run fundamental analysis for a single stock symbol."""
    logger.info(f"[FundamentalAgent] Analysing {symbol}")

    # Gather data
    fundamentals = get_fundamentals(symbol)
    quarterly = get_quarterly_financials(symbol)
    eps_surprise = get_eps_surprise(symbol)
    earnings_cal = get_earnings_calendar(symbol=symbol, days_ahead=90)
    price_target = get_price_target(symbol)
    sec_data = get_latest_filing_summary(symbol)

    # Compute EPS beat rate
    eps_beat_rate = 0.0
    if eps_surprise:
        beats = sum(
            1 for e in eps_surprise[:8]
            if e.get("surprise") and e["surprise"] > 0
        )
        eps_beat_rate = round(beats / min(len(eps_surprise), 8), 2)

    # Format earnings history for context
    eps_history = []
    for e in eps_surprise[:8]:
        eps_history.append({
            "period": e.get("period", ""),
            "estimate": e.get("estimate"),
            "actual": e.get("actual"),
            "surprise": e.get("surprise"),
            "surprise_percent": e.get("surprisepercent"),
        })

    # Next earnings date from calendar
    next_earnings = fundamentals.get("next_earnings_date", "")
    if not next_earnings and earnings_cal:
        for ev in earnings_cal:
            if ev.get("symbol", "").upper() == symbol.upper():
                next_earnings = ev.get("date", "")
                break

    # Quarterly revenue for trend analysis
    q_rev = quarterly.get("quarterly_revenue", {})
    q_gp = quarterly.get("quarterly_gross_profit", {})

    # SEC filing context
    sec_text = ""
    if sec_data.get("filings"):
        for filing in sec_data["filings"][:1]:
            sec_text = filing.get("text_excerpt", "")[:2000]

    context = {
        "symbol": symbol,
        "company_name": fundamentals.get("company_name", symbol),
        "sector": fundamentals.get("sector", ""),
        "industry": fundamentals.get("industry", ""),
        "revenue_growth_yoy": fundamentals.get("revenue_growth_yoy"),
        "gross_margins": fundamentals.get("gross_margins"),
        "operating_margins": fundamentals.get("operating_margins"),
        "profit_margins": fundamentals.get("profit_margins"),
        "pe_trailing": fundamentals.get("pe_trailing"),
        "pe_forward": fundamentals.get("pe_forward"),
        "peg_ratio": fundamentals.get("peg_ratio"),
        "price_to_sales": fundamentals.get("price_to_sales"),
        "free_cashflow": fundamentals.get("free_cashflow"),
        "debt_to_equity": fundamentals.get("debt_to_equity"),
        "market_cap": fundamentals.get("market_cap"),
        "eps_trailing": fundamentals.get("eps_trailing"),
        "eps_forward": fundamentals.get("eps_forward"),
        "next_earnings_date": next_earnings,
        "eps_history_last_8q": eps_history,
        "eps_computed_beat_rate": eps_beat_rate,
        "quarterly_revenue": q_rev,
        "quarterly_gross_profit": q_gp,
        "analyst_price_target": price_target,
        "sec_filing_excerpt": sec_text[:1500],
        "business_summary": fundamentals.get("business_summary", "")[:400],
        "macro_environment": state.macro_output.environment if state.macro_output else "unknown",
    }

    import datetime as _dt
    system_prompt = (
        "You are a senior fundamental analyst specialising in growth equity investing. "
        "Analyse the provided financial data for a single stock and produce a structured fundamental assessment. "
        "Be specific and data-driven. Do not make up numbers. If data is missing, acknowledge it. "
        f"Today's date: {_dt.date.today()}.\n\n"
        "You MUST respond with a single valid JSON object only — no markdown, no explanation, no code fences. "
        "Keys required: symbol (string), revenue_growth_yoy (number), revenue_trend (accelerating|stable|decelerating), "
        "gross_margin_trend (expanding|stable|contracting), eps_beat_rate_8q (number 0-1), "
        "guidance_tone (raised|maintained|lowered), moat_description (string), "
        "management_signal (buying|neutral|selling), valuation_comment (string), "
        "next_earnings_date (string), next_catalyst (string), thesis_intact (boolean), "
        "thesis_change_reason (string), fundamental_narrative (string, 4-6 sentences), "
        "key_risks (array of strings)."
    )

    user_prompt = (
        f"Analyse the fundamentals for {symbol}:\n\n{json.dumps(context, indent=2)}\n\n"
        "For revenue_growth_yoy use the actual decimal (e.g. 0.12 for 12%). "
        "For eps_beat_rate_8q use the computed_beat_rate from the data. Return JSON only."
    )

    data = call_claude_json(system_prompt, user_prompt, temperature=0.2)
    data["symbol"] = symbol
    return FundamentalOutput(**data)


@traceable("FundamentalAgent", tags=["layer2", "fundamental"])
def fundamental_node(state: AnalysisState) -> AnalysisState:
    """
    Run fundamental analysis for all watchlist stocks.
    """
    logger.info(f"[FundamentalAgent] Starting fundamental analysis for {state.watchlist}")

    fundamental_outputs = dict(state.fundamental_outputs)

    for symbol in state.watchlist:
        try:
            output = _analyse_single_stock(symbol, state)
            fundamental_outputs[symbol] = output
            logger.info(f"[FundamentalAgent] {symbol} complete — thesis_intact={output.thesis_intact}")
        except Exception as exc:
            msg = f"[FundamentalAgent] Error for {symbol}: {exc}"
            logger.error(msg)
            fallback = FundamentalOutput(
                symbol=symbol,
                revenue_growth_yoy=0.0,
                revenue_trend="stable",
                gross_margin_trend="stable",
                eps_beat_rate_8q=0.0,
                guidance_tone="no_guidance",
                moat_description="Data unavailable",
                management_signal="mixed",
                valuation_comment="Data unavailable",
                next_earnings_date="",
                next_catalyst="",
                thesis_intact=True,
                thesis_change_reason="",
                fundamental_narrative="Fundamental data unavailable due to fetch error.",
                key_risks=["Data fetch error"],
            )
            fundamental_outputs[symbol] = fallback
            state = AnalysisState(**{
                **state.model_dump(),
                "error_log": state.error_log + [msg],
            })

    return AnalysisState(**{
        **state.model_dump(),
        "fundamental_outputs": fundamental_outputs,
    })
