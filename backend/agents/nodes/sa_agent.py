"""
Seeking Alpha Agent — fetch and summarise SA articles using Claude claude-sonnet-4-6.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import yaml
from tools.llm_utils import call_claude_json, summarise_with_llm
from loguru import logger

from models.state import AnalysisState, SAOutput
from tools.sa_tools import (
    get_author_articles,
    get_article_content,
    get_ticker_articles,
    parse_article_metadata,
)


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
                "description": "One paragraph summarising the analyst community's view",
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
    """Load trusted analyst IDs from watchlist.yaml."""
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


def _summarise_article(title: str, content: str, tickers: list[str]) -> str:
    """Summarise a Seeking Alpha article using OpenAI gpt-4o-mini."""
    if not content:
        return f"[No content available for: {title}]"
    result = summarise_with_llm(title, content, tickers)
    bullets = "\n".join(f"- {b}" for b in result.get("thesis_bullets", []))
    return f"Rating: {result.get('rating', 'Not Rated')}\n{bullets}"


def sa_node(state: AnalysisState) -> AnalysisState:
    """
    Fetch Seeking Alpha articles from trusted analysts and watchlist tickers,
    summarise with Claude, then aggregate into SAOutput via GPT-4o.
    """
    logger.info("[SAAgent] Starting Seeking Alpha analysis")

    try:
        trusted_analysts = _load_trusted_analysts()
        lookback_days = 30

        all_summaries: list[dict] = []
        articles_processed = 0

        # Fetch articles from trusted analysts
        for analyst in trusted_analysts:
            analyst_id = analyst.get("id", "")
            analyst_name = analyst.get("name", analyst_id)
            if not analyst_id:
                continue

            try:
                articles = get_author_articles(analyst_id, since_days=lookback_days, page_size=5)
                logger.info(f"[SAAgent] Fetched {len(articles)} articles from analyst {analyst_name}")

                for article_raw in articles[:3]:  # cap at 3 per analyst
                    meta = parse_article_metadata(article_raw)
                    content = get_article_content(meta["id"]) if meta["id"] else ""
                    summary = _summarise_article(
                        meta["title"], content, meta["tickers"]
                    )
                    all_summaries.append({
                        "title": meta["title"],
                        "analyst": analyst_name,
                        "publish_date": meta["publish_date"],
                        "tickers": meta["tickers"],
                        "summary": summary,
                    })
                    articles_processed += 1
            except Exception as e:
                logger.warning(f"[SAAgent] Error fetching from analyst {analyst_name}: {e}")

        # Fetch articles for watchlist tickers
        for symbol in state.watchlist:
            try:
                ticker_articles = get_ticker_articles(symbol, since_days=lookback_days, page_size=3)
                for article_raw in ticker_articles[:2]:
                    meta = parse_article_metadata(article_raw)
                    # Only summarise if not already covered
                    if not any(s["title"] == meta["title"] for s in all_summaries):
                        content = get_article_content(meta["id"]) if meta["id"] else ""
                        summary = _summarise_article(
                            meta["title"], content, meta["tickers"] or [symbol]
                        )
                        all_summaries.append({
                            "title": meta["title"],
                            "analyst": meta.get("author", "SA Author"),
                            "publish_date": meta["publish_date"],
                            "tickers": meta["tickers"] or [symbol],
                            "summary": summary,
                        })
                        articles_processed += 1
            except Exception as e:
                logger.warning(f"[SAAgent] Error fetching ticker articles for {symbol}: {e}")

        logger.info(f"[SAAgent] Processed {articles_processed} articles total")

        # Aggregate with Claude
        import datetime as _dt
        context = {
            "watchlist_symbols": state.watchlist,
            "articles_processed": articles_processed,
            "article_summaries": all_summaries,
        }

        # Build analyst style context for richer prompting
        analyst_styles = {
            a.get("name", ""): a.get("style", "")
            for a in trusted_analysts if a.get("style")
        }
        style_context = ""
        if analyst_styles:
            style_context = "\n\nKnown analyst investing styles:\n" + "\n".join(
                f"- {name}: {style.strip()}" for name, style in analyst_styles.items()
            )

        system_prompt = (
            "You are a senior research analyst aggregating Seeking Alpha article insights. "
            "Extract ratings, thesis updates, and new investment candidates from the summaries. "
            f"Be objective and factual. Today's date: {_dt.date.today()}."
            f"{style_context}\n\n"
            "Pay special attention to 'Deep Value Investing' articles: capture their contrarian macro views, "
            "broad market assessments, and sector rotation signals in the analyst_consensus field.\n\n"
            "You MUST respond with a single valid JSON object only — no markdown, no explanation, no code fences. "
            "Keys required: articles_processed (number), "
            "watchlist_ratings (object mapping symbol to rating string like 'strong_buy'/'buy'/'hold'/'sell'), "
            "watchlist_thesis_updates (object mapping symbol to array of bullet strings), "
            "strong_buy_picks (array of objects with symbol/analyst/rationale keys), "
            "new_candidates (array of objects with symbol/thesis/source_article keys), "
            "rating_changes (array of objects with symbol/from_rating/to_rating/reason keys), "
            "analyst_consensus (string, 2-3 sentences including Deep Value Investing broad market view if available)."
        )

        user_prompt = (
            f"Here are summaries of recent Seeking Alpha articles:\n\n"
            f"{json.dumps(context, indent=2)}\n\n"
            "Aggregate these into a structured SAOutput. Return JSON only."
        )

        data = call_claude_json(system_prompt, user_prompt, temperature=0.2)
        data["articles_processed"] = articles_processed
        sa_output = SAOutput(**data)
        logger.info(f"[SAAgent] Complete — {articles_processed} articles, consensus: {sa_output.analyst_consensus[:60]}...")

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
