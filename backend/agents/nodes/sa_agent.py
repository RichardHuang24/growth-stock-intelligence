"""
Seeking Alpha Agent — fetch SA market news and synthesise through a
deep-value / contrarian investing lens using GPT-4o-mini.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import yaml
from tools.llm_utils import call_claude_json
from loguru import logger

from core.observability import traceable
from models.state import AnalysisState, SAOutput
from tools.sa_tools import get_sa_market_news, parse_article_metadata


SA_JSON_SCHEMA = {
    "name": "SAOutput",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "articles_processed": {"type": "integer"},
            "watchlist_ratings": {
                "type": "object",
                "additionalProperties": {"type": "string"},
                "description": "Map of ticker to rating string (strong_buy/buy/hold/sell/strong_sell)",
            },
            "watchlist_thesis_updates": {
                "type": "object",
                "additionalProperties": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "description": "Map of ticker to list of thesis update bullet strings",
            },
            "strong_buy_picks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "symbol": {"type": "string"},
                        "analyst": {"type": "string"},
                        "rationale": {"type": "string"},
                    },
                    "required": ["symbol", "analyst", "rationale"],
                    "additionalProperties": False,
                },
            },
            "new_candidates": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "symbol": {"type": "string"},
                        "thesis": {"type": "string"},
                        "source_article": {"type": "string"},
                    },
                    "required": ["symbol", "thesis", "source_article"],
                    "additionalProperties": False,
                },
            },
            "rating_changes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "symbol": {"type": "string"},
                        "from_rating": {"type": "string"},
                        "to_rating": {"type": "string"},
                        "reason": {"type": "string"},
                    },
                    "required": ["symbol", "from_rating", "to_rating", "reason"],
                    "additionalProperties": False,
                },
            },
            "analyst_consensus": {
                "type": "string",
                "description": "2-3 sentence summary of SA market news sentiment and deep-value read",
            },
        },
        "required": [
            "articles_processed",
            "watchlist_ratings",
            "watchlist_thesis_updates",
            "strong_buy_picks",
            "new_candidates",
            "rating_changes",
            "analyst_consensus",
        ],
        "additionalProperties": False,
    },
}


def _load_trusted_analysts() -> list[dict]:
    """Load trusted analyst profiles from watchlist.yaml."""
    try:
        config_path = os.getenv(
            "WATCHLIST_CONFIG_PATH",
            str(Path(__file__).parent.parent.parent / "config" / "watchlist.yaml"),
        )
        with open(config_path) as f:
            config = yaml.safe_load(f)
        return config.get("trusted_analysts", [])
    except Exception as exc:
        logger.warning(f"[SAAgent] Could not load trusted analysts: {exc}")
        return []


@traceable("SAAgent", tags=["layer2", "seeking_alpha"])
def sa_node(state: AnalysisState) -> AnalysisState:
    """
    Fetch Seeking Alpha market news, filter for watchlist tickers,
    then synthesise through a deep-value investing lens via LLM.
    """
    logger.info("[SAAgent] Starting Seeking Alpha analysis")

    try:
        trusted_analysts = _load_trusted_analysts()
        lookback_days = 30  # 1 month

        # ── Fetch SA market news (the available endpoint) ──────────────────
        logger.info("[SAAgent] Fetching SA market news (1-month window)")
        news_items = get_sa_market_news(size=40)
        logger.info(f"[SAAgent] Fetched {len(news_items)} SA news items")

        # ── Build article summaries ─────────────────────────────────────────
        summaries: list[dict] = []
        watchlist_set = {s.upper() for s in state.watchlist}

        for item in news_items:
            item_tickers = [t.upper() for t in item.get("tickers", [])]
            # Tag whether this news item is relevant to our watchlist
            relevant_tickers = [t for t in item_tickers if t in watchlist_set]
            summaries.append({
                "title": item["title"],
                "publish_on": item["publish_on"],
                "tickers": item_tickers,
                "watchlist_tickers": relevant_tickers,
                "content_snippet": item["content"][:500],
                "is_watchlist_relevant": bool(relevant_tickers),
            })

        articles_processed = len(summaries)
        watchlist_relevant = [s for s in summaries if s["is_watchlist_relevant"]]
        logger.info(f"[SAAgent] {len(watchlist_relevant)}/{articles_processed} items relevant to watchlist")

        # ── Build analyst style context ─────────────────────────────────────
        analyst_style_text = ""
        for analyst in trusted_analysts:
            name = analyst.get("name", "")
            style = analyst.get("style", "").strip()
            if name and style:
                analyst_style_text += f"\n\n## {name} investing style:\n{style}"

        # ── LLM synthesis ───────────────────────────────────────────────────
        import datetime as _dt

        system_prompt = (
            "You are a senior investment analyst with deep expertise in value investing and growth markets. "
            "You are analysing Seeking Alpha market news through the lens of a DEEP VALUE INVESTOR. "
            f"Today is {_dt.date.today()}. Lookback window: 30 days (1 month).\n\n"
            "Deep Value Investing style guide:"
            f"{analyst_style_text}\n\n"
            "Key principles to apply:\n"
            "- Look for contrarian opportunities: stocks punished by short-term news but fundamentally sound\n"
            "- Identify sentiment extremes (fear/panic = potential opportunity)\n"
            "- Note earnings beats/misses and whether the market reaction is rational\n"
            "- Flag any broad market signals (Fed, macro, sector rotation)\n"
            "- Be disciplined: only flag strong_buy when margin of safety is clear from the news\n\n"
            "You MUST respond with a single valid JSON object only — no markdown, no code fences.\n"
            "Required keys:\n"
            "- articles_processed (integer)\n"
            "- watchlist_ratings: object mapping each watchlist symbol to one of: "
            "'strong_buy' | 'buy' | 'hold' | 'sell' | 'strong_sell'\n"
            "- watchlist_thesis_updates: object mapping each watchlist symbol to array of 2-4 bullet strings "
            "based on recent SA news\n"
            "- strong_buy_picks: array of {symbol, analyst, rationale} — only include if clear deep-value case\n"
            "- new_candidates: array of {symbol, thesis, source_article} — stocks not on watchlist worth watching\n"
            "- rating_changes: array of {symbol, from_rating, to_rating, reason} — if news changes prior view\n"
            "- analyst_consensus: 2-3 sentences summarising the broad market news sentiment AND the deep-value "
            "contrarian read on current market conditions"
        )

        context = {
            "watchlist_symbols": state.watchlist,
            "total_sa_news_items": articles_processed,
            "watchlist_relevant_items": watchlist_relevant[:15],
            "all_recent_headlines": [s["title"] for s in summaries[:30]],
            "top_mentioned_tickers": _top_tickers(summaries, top_n=10),
        }

        user_prompt = (
            f"Here is the latest Seeking Alpha market news (past 30 days):\n\n"
            f"{json.dumps(context, indent=2)}\n\n"
            f"Watchlist: {state.watchlist}\n\n"
            "Apply the deep-value investing framework. Flag contrarian opportunities. "
            "Return structured JSON only."
        )

        data = call_claude_json(system_prompt, user_prompt, temperature=0.2, max_tokens=2048)
        data["articles_processed"] = articles_processed

        # Ensure all watchlist symbols have ratings and updates
        for sym in state.watchlist:
            if sym not in data.get("watchlist_ratings", {}):
                data.setdefault("watchlist_ratings", {})[sym] = "hold"
            if sym not in data.get("watchlist_thesis_updates", {}):
                data.setdefault("watchlist_thesis_updates", {})[sym] = []

        sa_output = SAOutput(**data)
        logger.info(
            f"[SAAgent] Complete — {articles_processed} items, "
            f"consensus: {sa_output.analyst_consensus[:80]}..."
        )

        return AnalysisState(**{**state.model_dump(), "sa_output": sa_output})

    except Exception as exc:
        msg = f"[SAAgent] Error: {exc}"
        logger.error(msg)
        fallback = SAOutput(
            articles_processed=0,
            watchlist_ratings={sym: "hold" for sym in state.watchlist},
            watchlist_thesis_updates={sym: [] for sym in state.watchlist},
            strong_buy_picks=[],
            new_candidates=[],
            rating_changes=[],
            analyst_consensus="Seeking Alpha data unavailable — running with fallback.",
        )
        return AnalysisState(**{
            **state.model_dump(),
            "sa_output": fallback,
            "error_log": state.error_log + [msg],
        })


def _top_tickers(summaries: list[dict], top_n: int = 10) -> list[dict]:
    """Count ticker mentions across all news items."""
    from collections import Counter
    counts: Counter = Counter()
    for s in summaries:
        for t in s.get("tickers", []):
            if t:
                counts[t] += 1
    return [{"symbol": sym, "mentions": cnt} for sym, cnt in counts.most_common(top_n)]
