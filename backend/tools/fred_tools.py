"""
FRED API tools — macro economic data.
"""
from __future__ import annotations

import os
from typing import Optional

import httpx
from loguru import logger

FRED_BASE = "https://api.stlouisfed.org/fred"


def _fred_api_key() -> str:
    key = os.getenv("FRED_API_KEY", "")
    if not key:
        logger.warning("[fred_tools] FRED_API_KEY not set")
    return key


def get_series_latest(series_id: str, limit: int = 10) -> list[dict]:
    """
    Fetch the latest *limit* observations for a FRED series.
    Returns list of {"date": str, "value": float}.
    """
    api_key = _fred_api_key()
    if not api_key:
        return []
    try:
        url = f"{FRED_BASE}/series/observations"
        params = {
            "series_id": series_id,
            "api_key": api_key,
            "file_type": "json",
            "sort_order": "desc",
            "limit": limit,
        }
        resp = httpx.get(url, params=params, timeout=15)
        resp.raise_for_status()
        observations = resp.json().get("observations", [])
        result = []
        for obs in observations:
            val_str = obs.get("value", ".")
            if val_str == ".":
                continue
            try:
                result.append({"date": obs["date"], "value": float(val_str)})
            except ValueError:
                pass
        return result
    except Exception as exc:
        logger.error(f"[fred_tools] get_series_latest({series_id}): {exc}")
        return []


def get_latest_value(series_id: str) -> Optional[float]:
    """Return the single most recent non-null value for a series."""
    obs = get_series_latest(series_id, limit=5)
    if obs:
        return obs[0]["value"]
    return None


def get_macro_snapshot() -> dict:
    """
    Fetch key macro indicators from FRED.
    Returns a dict with current values for:
      - FEDFUNDS  (Federal Funds Rate)
      - T10Y2Y    (10Y-2Y Yield Spread, yield curve)
      - CPIAUCSL  (CPI All Urban Consumers, YoY we compute approximate)
      - UNRATE    (Unemployment Rate)
      - DGS10     (10Y Treasury)
      - DGS2      (2Y Treasury)
    """
    series_map = {
        "FEDFUNDS": "fed_funds_rate",
        "T10Y2Y": "yield_spread_10y_2y",
        "CPIAUCSL": "cpi",
        "UNRATE": "unemployment_rate",
        "DGS10": "treasury_10y",
        "DGS2": "treasury_2y",
    }

    snapshot: dict = {}
    for series_id, label in series_map.items():
        val = get_latest_value(series_id)
        snapshot[label] = val
        logger.info(f"[fred_tools] {series_id} ({label}) = {val}")

    # Approximate YoY CPI change
    cpi_series = get_series_latest("CPIAUCSL", limit=14)
    if len(cpi_series) >= 13:
        latest_cpi = cpi_series[0]["value"]
        year_ago_cpi = cpi_series[12]["value"]
        snapshot["cpi_yoy_approx"] = round((latest_cpi - year_ago_cpi) / year_ago_cpi * 100, 2)
    else:
        snapshot["cpi_yoy_approx"] = None

    # Historical series for trend context (last 6 months)
    fed_history = get_series_latest("FEDFUNDS", limit=6)
    snapshot["fed_funds_history"] = fed_history

    yield_history = get_series_latest("T10Y2Y", limit=30)
    snapshot["yield_spread_history"] = yield_history

    return snapshot
