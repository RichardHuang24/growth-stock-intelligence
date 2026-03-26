"""
Seeking Alpha Premium API tools via RapidAPI.
"""
from __future__ import annotations

import os
import datetime
from typing import Optional

import httpx
from loguru import logger

def _sa_host() -> str:
    return os.getenv("SA_RAPIDAPI_HOST", "seeking-alpha21.p.rapidapi.com")


def _sa_base() -> str:
    return f"https://{_sa_host()}"


def _headers() -> dict:
    api_key = os.getenv("RAPIDAPI_KEY", "")
    if not api_key:
        logger.warning("[sa_tools] RAPIDAPI_KEY not set")
    return {
        "x-rapidapi-key": api_key,
        "x-rapidapi-host": _sa_host(),
        "Content-Type": "application/json",
    }


def _get(path: str, params: dict = None) -> dict | list:
    try:
        resp = httpx.get(
            f"{_sa_base()}{path}",
            params=params or {},
            headers=_headers(),
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.error(f"[sa_tools] GET {path}: {exc}")
        return {}


def get_author_articles(
    author_id: str,
    since_days: int = 30,
    page_size: int = 10,
) -> list[dict]:
    """
    Fetch recent articles from a specific Seeking Alpha author.
    Returns list of article metadata dicts.
    """
    since_date = (datetime.date.today() - datetime.timedelta(days=since_days)).strftime("%Y-%m-%d")
    data = _get("/articles/v2/list", {
        "author_ids": author_id,
        "since": since_date,
        "size": page_size,
        "number": 1,
    })
    if isinstance(data, dict):
        return data.get("data", [])
    return []


def get_article_content(article_id: str) -> str:
    """
    Fetch full article content by article ID.
    Returns content as a string (HTML stripped or raw).
    """
    data = _get(f"/articles/v2/get-details", {"id": article_id})
    if isinstance(data, dict):
        included = data.get("included", [])
        for item in included:
            if item.get("type") == "article_content":
                content = item.get("attributes", {}).get("content", "")
                # Basic HTML tag stripping
                import re
                content = re.sub(r"<[^>]+>", " ", content)
                content = re.sub(r"\s+", " ", content).strip()
                return content[:8000]  # cap to 8k chars for context
    return ""


def get_ticker_articles(
    symbol: str,
    since_days: int = 30,
    page_size: int = 10,
) -> list[dict]:
    """
    Fetch recent articles about a specific ticker.
    """
    since_date = (datetime.date.today() - datetime.timedelta(days=since_days)).strftime("%Y-%m-%d")
    data = _get("/articles/v2/list", {
        "ticker_slugs": symbol.lower(),
        "since": since_date,
        "size": page_size,
        "number": 1,
    })
    if isinstance(data, dict):
        return data.get("data", [])
    return []


def get_ticker_ratings(symbol: str) -> list[dict]:
    """
    Fetch analyst ratings for a ticker on Seeking Alpha.
    """
    data = _get("/analysis/v2/list", {
        "ticker_slug": symbol.lower(),
        "size": 10,
        "number": 1,
    })
    if isinstance(data, dict):
        return data.get("data", [])
    return []


def get_quant_rating(symbol: str) -> dict:
    """
    Fetch the Seeking Alpha quant rating for a ticker.
    """
    data = _get("/symbols/get-ratings", {"ticker_slugs": symbol.lower()})
    if isinstance(data, dict):
        return data
    return {}


def search_author_by_slug(slug: str) -> dict:
    """
    Attempt to find an SA author by their profile slug (e.g. 'deep-value-investing').
    Returns author info dict if found, else empty dict.
    """
    data = _get("/authors/v2/get-details", {"slug": slug})
    if isinstance(data, dict):
        return data
    return {}


def parse_article_metadata(article: dict) -> dict:
    """
    Extract key fields from a Seeking Alpha article data dict.
    """
    attrs = article.get("attributes", {})
    relationships = article.get("relationships", {})

    tickers = []
    try:
        ticker_data = relationships.get("primaryTickers", {}).get("data", [])
        tickers = [t.get("id", "").upper() for t in ticker_data]
    except Exception:
        pass

    return {
        "id": article.get("id", ""),
        "title": attrs.get("title", ""),
        "publish_date": attrs.get("publishOn", ""),
        "author": attrs.get("authorId", ""),
        "tickers": tickers,
        "summary": attrs.get("summary", "")[:300],
        "is_pro": attrs.get("isPaywalled", False),
    }
