"""
yfinance tools — price data, fundamentals, OHLCV series.
"""
from __future__ import annotations

import datetime
from typing import Optional

import pandas as pd
import yfinance as yf
from loguru import logger


def get_price_history(
    symbol: str,
    period: str = "6mo",
    interval: str = "1d",
) -> pd.DataFrame:
    """Return OHLCV DataFrame for *symbol*."""
    try:
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval, auto_adjust=True)
        if df.empty:
            logger.warning(f"[yfinance_tools] Empty price history for {symbol}")
        return df
    except Exception as exc:
        logger.error(f"[yfinance_tools] get_price_history({symbol}): {exc}")
        return pd.DataFrame()


def get_multi_price_history(
    symbols: list[str],
    period: str = "6mo",
    interval: str = "1d",
) -> dict[str, pd.DataFrame]:
    """Return dict of OHLCV DataFrames keyed by symbol."""
    result: dict[str, pd.DataFrame] = {}
    for sym in symbols:
        result[sym] = get_price_history(sym, period=period, interval=interval)
    return result


def get_current_price(symbol: str) -> Optional[float]:
    """Return the most recent closing price."""
    try:
        df = get_price_history(symbol, period="5d", interval="1d")
        if df.empty:
            return None
        return float(df["Close"].iloc[-1])
    except Exception as exc:
        logger.error(f"[yfinance_tools] get_current_price({symbol}): {exc}")
        return None


def get_fundamentals(symbol: str) -> dict:
    """
    Return a dictionary of fundamental metrics from yfinance info.
    Includes: PE, EPS, revenue, gross margin, FCF, debt/equity, market cap, etc.
    """
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info or {}

        # Income statement derived
        revenue = info.get("totalRevenue")
        revenue_growth = info.get("revenueGrowth")
        gross_margins = info.get("grossMargins")
        operating_margins = info.get("operatingMargins")
        profit_margins = info.get("profitMargins")

        # Balance sheet derived
        debt_equity = info.get("debtToEquity")
        current_ratio = info.get("currentRatio")
        free_cashflow = info.get("freeCashflow")

        # Valuation
        pe_trailing = info.get("trailingPE")
        pe_forward = info.get("forwardPE")
        peg_ratio = info.get("pegRatio")
        price_to_sales = info.get("priceToSalesTrailing12Months")
        enterprise_to_ebitda = info.get("enterpriseToEbitda")

        # EPS
        eps_trailing = info.get("trailingEps")
        eps_forward = info.get("forwardEps")

        # Market data
        market_cap = info.get("marketCap")
        beta = info.get("beta")
        shares_outstanding = info.get("sharesOutstanding")
        short_ratio = info.get("shortRatio")
        short_float = info.get("shortPercentOfFloat")

        # Earnings date
        next_earnings_date = ""
        try:
            cal = ticker.calendar
            if cal is not None and not cal.empty:
                earnings_date_col = None
                for col in cal.columns:
                    if "Earnings" in str(col):
                        earnings_date_col = col
                        break
                if earnings_date_col and len(cal) > 0:
                    val = cal[earnings_date_col].iloc[0]
                    if hasattr(val, "strftime"):
                        next_earnings_date = val.strftime("%Y-%m-%d")
                    else:
                        next_earnings_date = str(val)
        except Exception:
            pass

        return {
            "symbol": symbol,
            "company_name": info.get("longName", symbol),
            "sector": info.get("sector", ""),
            "industry": info.get("industry", ""),
            "revenue": revenue,
            "revenue_growth_yoy": revenue_growth,
            "gross_margins": gross_margins,
            "operating_margins": operating_margins,
            "profit_margins": profit_margins,
            "debt_to_equity": debt_equity,
            "current_ratio": current_ratio,
            "free_cashflow": free_cashflow,
            "pe_trailing": pe_trailing,
            "pe_forward": pe_forward,
            "peg_ratio": peg_ratio,
            "price_to_sales": price_to_sales,
            "enterprise_to_ebitda": enterprise_to_ebitda,
            "eps_trailing": eps_trailing,
            "eps_forward": eps_forward,
            "market_cap": market_cap,
            "beta": beta,
            "shares_outstanding": shares_outstanding,
            "short_ratio": short_ratio,
            "short_float": short_float,
            "next_earnings_date": next_earnings_date,
            "business_summary": info.get("longBusinessSummary", "")[:500],
        }
    except Exception as exc:
        logger.error(f"[yfinance_tools] get_fundamentals({symbol}): {exc}")
        return {"symbol": symbol}


def get_quarterly_financials(symbol: str) -> dict:
    """
    Return quarterly income statement and earnings data for trend analysis.
    """
    try:
        ticker = yf.Ticker(symbol)
        result = {}

        # Quarterly income statement
        try:
            qf = ticker.quarterly_income_stmt
            if qf is not None and not qf.empty:
                # Get last 8 quarters
                cols = qf.columns[:8] if len(qf.columns) >= 8 else qf.columns
                revenue_row = None
                gp_row = None
                for idx in qf.index:
                    idx_str = str(idx).lower()
                    if "total revenue" in idx_str or "revenue" in idx_str:
                        revenue_row = idx
                    if "gross profit" in idx_str:
                        gp_row = idx

                if revenue_row is not None:
                    result["quarterly_revenue"] = {
                        str(c.date() if hasattr(c, "date") else c): float(qf.loc[revenue_row, c])
                        for c in cols
                        if pd.notna(qf.loc[revenue_row, c])
                    }
                if gp_row is not None:
                    result["quarterly_gross_profit"] = {
                        str(c.date() if hasattr(c, "date") else c): float(qf.loc[gp_row, c])
                        for c in cols
                        if pd.notna(qf.loc[gp_row, c])
                    }
        except Exception as e:
            logger.debug(f"[yfinance_tools] quarterly income stmt {symbol}: {e}")

        # Earnings history (beat/miss)
        try:
            earnings_hist = ticker.earnings_history
            if earnings_hist is not None and not earnings_hist.empty:
                records = []
                for _, row in earnings_hist.head(8).iterrows():
                    records.append({
                        "date": str(row.get("Date", "")),
                        "eps_estimate": row.get("EPS Estimate"),
                        "eps_actual": row.get("Reported EPS"),
                        "surprise_pct": row.get("Surprise(%)"),
                    })
                result["earnings_history"] = records
        except Exception as e:
            logger.debug(f"[yfinance_tools] earnings history {symbol}: {e}")

        return result
    except Exception as exc:
        logger.error(f"[yfinance_tools] get_quarterly_financials({symbol}): {exc}")
        return {}


def get_52w_range(symbol: str) -> dict:
    """Return 52-week high, low, and current price."""
    try:
        df = get_price_history(symbol, period="1y", interval="1d")
        if df.empty:
            return {}
        high_52w = float(df["High"].max())
        low_52w = float(df["Low"].min())
        current = float(df["Close"].iloc[-1])
        pct_from_high = (current - high_52w) / high_52w * 100
        pct_from_low = (current - low_52w) / low_52w * 100
        return {
            "high_52w": high_52w,
            "low_52w": low_52w,
            "current": current,
            "pct_from_52w_high": round(pct_from_high, 2),
            "pct_from_52w_low": round(pct_from_low, 2),
        }
    except Exception as exc:
        logger.error(f"[yfinance_tools] get_52w_range({symbol}): {exc}")
        return {}


def get_sector_etf_performance(etfs: list[str]) -> dict[str, dict]:
    """
    Return 1W, 1M, 3M performance for a list of sector ETFs.
    """
    result: dict[str, dict] = {}
    try:
        # Download 3 months of data for all ETFs at once
        data = yf.download(
            tickers=etfs,
            period="3mo",
            interval="1d",
            auto_adjust=True,
            group_by="ticker",
            progress=False,
        )

        today_idx = -1

        for sym in etfs:
            try:
                if len(etfs) == 1:
                    close = data["Close"]
                else:
                    close = data[sym]["Close"]

                close = close.dropna()
                if len(close) < 2:
                    continue

                current = float(close.iloc[-1])

                def pct_change(days: int) -> Optional[float]:
                    if len(close) > days:
                        ref = float(close.iloc[-days - 1])
                        return round((current - ref) / ref * 100, 2)
                    return None

                result[sym] = {
                    "current_price": current,
                    "perf_1w": pct_change(5),
                    "perf_1m": pct_change(21),
                    "perf_3m": pct_change(63),
                }
            except Exception as e:
                logger.debug(f"[yfinance_tools] ETF perf {sym}: {e}")
    except Exception as exc:
        logger.error(f"[yfinance_tools] get_sector_etf_performance: {exc}")
    return result
