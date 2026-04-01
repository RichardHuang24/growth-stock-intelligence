"""
Sector Agent — analyse sector rotation, relative strength, and themes.
"""
from __future__ import annotations

import json
import os

from tools.llm_utils import call_claude_json
from loguru import logger

from core.observability import traceable
from models.state import AnalysisState, SectorOutput
from tools.yfinance_tools import get_sector_etf_performance, get_price_history
from tools.finnhub_tools import get_industry_news


SECTOR_JSON_SCHEMA = {
    "name": "SectorOutput",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "strongest_sectors": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Top 3 sectors by recent relative strength",
            },
            "weakest_sectors": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Bottom 3 weakest sectors",
            },
            "dominant_themes": {
                "type": "array",
                "items": {"type": "string"},
                "description": "2-4 dominant investment themes driving sector moves",
            },
            "watchlist_sector_position": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "Map of sector ETF to positioning description (e.g. XLK: overweight)",
            },
            "key_catalysts": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Upcoming sector-level catalysts",
            },
            "demand_drivers": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Structural demand drivers for growth sectors",
            },
            "new_candidates": {
                "type": "array",
                "items": {"type": "string"},
                "description": "New stock candidates suggested by sector analysis (ticker symbols)",
            },
            "sector_narrative": {
                "type": "string",
                "description": "One paragraph narrative of the sector landscape",
            },
        },
        "required": [
            "strongest_sectors",
            "weakest_sectors",
            "dominant_themes",
            "watchlist_sector_position",
            "key_catalysts",
            "demand_drivers",
            "new_candidates",
            "sector_narrative",
        ],
        "additionalProperties": False,
    },
}

SECTOR_ETFS = ["XLK", "SMH", "SOXX", "XBI", "ARKK", "ARKG", "XLC", "XLRE", "XLF", "XLE", "XLV"]


@traceable("SectorAgent", tags=["layer1", "sector"])
def sector_node(state: AnalysisState) -> AnalysisState:
    """
    Fetch sector ETF performance data and call GPT-4o to produce a SectorOutput.
    """
    logger.info("[SectorAgent] Starting sector analysis")

    try:
        # Fetch sector ETF performance
        etf_perf = get_sector_etf_performance(SECTOR_ETFS)
        logger.info(f"[SectorAgent] ETF performance fetched for {len(etf_perf)} ETFs")

        # Fetch SPY as benchmark
        spy_perf = get_sector_etf_performance(["SPY"])
        spy_data = spy_perf.get("SPY", {})

        # Fetch tech/growth industry news
        tech_news = get_industry_news("technology")[:8]
        general_news = get_industry_news("general")[:5]
        news_headlines = [n.get("headline", "") for n in (tech_news + general_news) if n.get("headline")]

        # Build relative performance vs SPY
        relative_performance = {}
        spy_1w = spy_data.get("perf_1w", 0) or 0
        spy_1m = spy_data.get("perf_1m", 0) or 0
        spy_3m = spy_data.get("perf_3m", 0) or 0

        for sym, perf in etf_perf.items():
            relative_performance[sym] = {
                "abs_1w": perf.get("perf_1w"),
                "abs_1m": perf.get("perf_1m"),
                "abs_3m": perf.get("perf_3m"),
                "rel_1w_vs_spy": round((perf.get("perf_1w") or 0) - spy_1w, 2),
                "rel_1m_vs_spy": round((perf.get("perf_1m") or 0) - spy_1m, 2),
                "rel_3m_vs_spy": round((perf.get("perf_3m") or 0) - spy_3m, 2),
                "current_price": perf.get("current_price"),
            }

        # Sort by 1M relative performance
        sorted_by_rel = sorted(
            [(sym, d["rel_1m_vs_spy"]) for sym, d in relative_performance.items() if d["rel_1m_vs_spy"] is not None],
            key=lambda x: x[1],
            reverse=True,
        )

        # Context for watchlist symbols
        watchlist_context = []
        for sym in state.watchlist:
            sym_perf = get_sector_etf_performance([sym]).get(sym, {})
            watchlist_context.append({
                "symbol": sym,
                "perf_1w": sym_perf.get("perf_1w"),
                "perf_1m": sym_perf.get("perf_1m"),
                "perf_3m": sym_perf.get("perf_3m"),
            })

        context = {
            "sector_etf_performance": relative_performance,
            "ranked_by_1m_relative_strength": sorted_by_rel[:10],
            "spy_benchmark": {"perf_1w": spy_1w, "perf_1m": spy_1m, "perf_3m": spy_3m},
            "watchlist_performance": watchlist_context,
            "recent_news_headlines": news_headlines[:10],
            "macro_environment": state.macro_output.environment if state.macro_output else "unknown",
        }

        # LLM call
        import datetime as _dt
        system_prompt = (
            "You are a senior sector analyst specialising in growth equity investing. "
            "Analyse sector rotation data and identify the best positioning for growth stock investors. "
            f"Focus on technology, semiconductors, biotech, and disruptive growth sectors. Today's date: {_dt.date.today()}.\n\n"
            "You MUST respond with a single valid JSON object only — no markdown, no explanation, no code fences. "
            "Keys required: strongest_sectors (array of strings), weakest_sectors (array of strings), "
            "dominant_themes (array of strings), watchlist_sector_position (object mapping symbol to position description), "
            "key_catalysts (array of strings), demand_drivers (array of strings), "
            "new_candidates (array of ticker strings), sector_narrative (string, 3-5 sentences)."
        )

        user_prompt = (
            f"Here is the current sector rotation data:\n\n{json.dumps(context, indent=2)}\n\n"
            "Identify the strongest/weakest sectors, dominant themes, and positioning guidance. Return JSON only."
        )

        data = call_claude_json(system_prompt, user_prompt, temperature=0.2)
        sector_output = SectorOutput(**data)
        logger.info(
            f"[SectorAgent] Complete — strongest: {sector_output.strongest_sectors}, "
            f"themes: {sector_output.dominant_themes}"
        )

        return AnalysisState(**{**state.model_dump(), "sector_output": sector_output})

    except Exception as exc:
        msg = f"[SectorAgent] Error: {exc}"
        logger.error(msg)
        fallback = SectorOutput(
            strongest_sectors=[],
            weakest_sectors=[],
            dominant_themes=["AI infrastructure", "Semiconductor cycle"],
            watchlist_sector_position={},
            key_catalysts=[],
            demand_drivers=[],
            new_candidates=[],
            sector_narrative="Sector data unavailable — running with fallback.",
        )
        return AnalysisState(**{
            **state.model_dump(),
            "sector_output": fallback,
            "error_log": state.error_log + [msg],
        })
