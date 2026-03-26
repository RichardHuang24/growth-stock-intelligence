"""
Finnhub tools — news, earnings calendar, economic calendar, company info.
"""
from __future__ import annotations

import os
import time
import datetime
from typing import Optional

import httpx
from loguru import logger

FINNHUB_BASE = "https://finnhub.io/api/v1"


def _api_key() -> str:
    key = os.getenv("FINNHUB_API_KEY", "")
    if not key:
        logger.warning("[finnhub_tools] FINNHUB_API_KEY not set")
    return key


def _get(endpoint: str, params: dict) -> dict | list:
    api_key = _api_key()
    if not api_key:
        return {}
    params["token"] = api_key
    try:
        resp = httpx.get(f"{FINNHUB_BASE}/{endpoint}", params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.error(f"[finnhub_tools] GET {endpoint}: {exc}")
        return {}


def get_company_news(symbol: str, days_back: int = 7) -> list[dict]:
    """Return recent news articles for *symbol*."""
    end = datetime.date.today()
    start = end - datetime.timedelta(days=days_back)
    data = _get("company-news", {
        "symbol": symbol,
        "from": start.strftime("%Y-%m-%d"),
        "to": end.strftime("%Y-%m-%d"),
    })
    if isinstance(data, list):
        return data[:20]  # cap at 20 articles
    return []


def get_earnings_calendar(
    symbol: Optional[str] = None,
    days_ahead: int = 90,
) -> list[dict]:
    """
    Return upcoming earnings dates.
    If symbol is provided, filter to that symbol.
    """
    today = datetime.date.today()
    end = today + datetime.timedelta(days=days_ahead)
    params = {
        "from": today.strftime("%Y-%m-%d"),
        "to": end.strftime("%Y-%m-%d"),
    }
    if symbol:
        params["symbol"] = symbol

    data = _get("calendar/earnings", params)
    if isinstance(data, dict):
        return data.get("earningsCalendar", [])
    return []


def get_eps_estimates(symbol: str) -> list[dict]:
    """Return EPS estimates for a symbol."""
    data = _get("stock/eps-estimate", {"symbol": symbol, "freq": "quarterly"})
    if isinstance(data, dict):
        return data.get("data", [])
    return []


def get_eps_surprise(symbol: str) -> list[dict]:
    """Return historical EPS surprise (actual vs estimate)."""
    data = _get("stock/earnings", {"symbol": symbol, "limit": 8})
    if isinstance(data, list):
        return data
    return []


def get_economic_calendar() -> list[dict]:
    """Return upcoming economic events."""
    today = datetime.date.today()
    end = today + datetime.timedelta(days=14)
    data = _get("calendar/economic", {
        "from": today.strftime("%Y-%m-%d"),
        "to": end.strftime("%Y-%m-%d"),
    })
    if isinstance(data, dict):
        return data.get("economicCalendar", [])
    return []


def get_industry_news(category: str = "technology", min_id: int = 0) -> list[dict]:
    """
    Return general market/industry news.
    category options: general, forex, crypto, merger, technology, etc.
    """
    data = _get("news", {"category": category, "minId": min_id})
    if isinstance(data, list):
        return data[:15]
    return []


def get_company_profile(symbol: str) -> dict:
    """Return Finnhub company profile."""
    data = _get("stock/profile2", {"symbol": symbol})
    if isinstance(data, dict):
        return data
    return {}


def get_recommendation_trends(symbol: str) -> list[dict]:
    """Return analyst recommendation trends."""
    data = _get("stock/recommendation", {"symbol": symbol})
    if isinstance(data, list):
        return data[:4]
    return []


def get_price_target(symbol: str) -> dict:
    """Return analyst price target."""
    data = _get("stock/price-target", {"symbol": symbol})
    if isinstance(data, dict):
        return data
    return {}
