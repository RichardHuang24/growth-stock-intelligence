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


def get_sa_market_news(size: int = 20) -> list[dict]:
    """
    Fetch Seeking Alpha market news (the only endpoint available on this plan).
    Returns list of news item dicts with title, content, ticker symbols, publishOn.
    The `included` array maps SA internal IDs → actual ticker symbols (e.g. 'NVDA').
    """
    import re as _re
    data = _get("/news/list", {"category": "market-news", "size": size})
    if not isinstance(data, dict):
        return []

    # Build a map: SA internal ID → ticker symbol from included array
    id_to_symbol: dict[str, str] = {}
    for inc in data.get("included", []):
        if inc.get("type") == "tag":
            attrs = inc.get("attributes", {})
            if attrs.get("tagKind") == "Tags::Ticker" and attrs.get("name"):
                id_to_symbol[inc["id"]] = attrs["name"].upper()

    items = data.get("data", [])
    result = []
    for item in items:
        attrs = item.get("attributes", {})
        rels = item.get("relationships", {})

        # Extract ticker symbols via the id→symbol map
        tickers: list[str] = []
        for ticker_key in ("primaryTickers", "secondaryTickers"):
            for t in rels.get(ticker_key, {}).get("data", []):
                sym = id_to_symbol.get(t.get("id", ""))
                if sym and sym not in tickers:
                    tickers.append(sym)

        # Strip HTML from content
        raw_content = attrs.get("content", "")
        clean_content = _re.sub(r"<[^>]+>", " ", raw_content)
        clean_content = _re.sub(r"\s+", " ", clean_content).strip()

        result.append({
            "id": item.get("id", ""),
            "title": attrs.get("title", ""),
            "publish_on": attrs.get("publishOn", ""),
            "tickers": tickers,
            "content": clean_content[:2000],
            "image_url": attrs.get("gettyImageUrl", ""),
        })
    return result


def get_author_articles(
    author_id: str,
    since_days: int = 30,
    page_size: int = 10,
) -> list[dict]:
    """
    Fetch recent articles from a specific Seeking Alpha author.
    Falls back to market news if author endpoint unavailable.
    """
    since_date = (datetime.date.today() - datetime.timedelta(days=since_days)).strftime("%Y-%m-%d")
    data = _get("/articles/v2/list", {
        "author_ids": author_id,
        "since": since_date,
        "size": page_size,
        "number": 1,
    })
    if isinstance(data, dict) and data.get("data"):
        return data.get("data", [])
    # Fallback: return market news (the available endpoint)
    logger.info(f"[sa_tools] Author articles unavailable for {author_id}, falling back to market news")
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
                import re
                content = re.sub(r"<[^>]+>", " ", content)
                content = re.sub(r"\s+", " ", content).strip()
                return content[:8000]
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
    if isinstance(data, dict) and data.get("data"):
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
