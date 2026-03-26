"""
Technical indicator calculations using pandas-ta and scipy.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from loguru import logger
from scipy import stats

try:
    import pandas_ta as ta
except ImportError:
    ta = None
    logger.warning("[technical_calculator] pandas_ta not available")


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute all technical indicators on a standard OHLCV DataFrame.
    Returns the input DataFrame augmented with indicator columns.

    Indicators computed:
    - EMA(20), EMA(50), EMA(200)
    - Bollinger Bands(20, 2)
    - RSI(14)
    - MACD(12, 26, 9)
    - ATR(14)
    - Volume SMA(20)
    """
    if df is None or df.empty:
        return df

    df = df.copy()

    if ta is None:
        # Fallback: compute manually with pandas
        df["EMA_20"] = df["Close"].ewm(span=20, adjust=False).mean()
        df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
        df["EMA_200"] = df["Close"].ewm(span=200, adjust=False).mean()
        df["Volume_SMA20"] = df["Volume"].rolling(20).mean()
        return df

    # EMAs
    df.ta.ema(length=20, append=True)
    df.ta.ema(length=50, append=True)
    df.ta.ema(length=200, append=True)

    # Bollinger Bands
    df.ta.bbands(length=20, std=2, append=True)

    # RSI
    df.ta.rsi(length=14, append=True)

    # MACD
    df.ta.macd(fast=12, slow=26, signal=9, append=True)

    # ATR
    df.ta.atr(length=14, append=True)

    # Volume SMA
    df["Volume_SMA20"] = df["Volume"].rolling(20).mean()

    return df


def get_ema_alignment(df: pd.DataFrame) -> str:
    """
    Determine EMA alignment (bullish stack, bearish stack, mixed).
    Bullish: price > EMA20 > EMA50 > EMA200
    Bearish: price < EMA20 < EMA50 < EMA200
    """
    try:
        row = df.iloc[-1]
        close = row.get("Close", 0)
        ema20_col = _find_col(df, "EMA_20")
        ema50_col = _find_col(df, "EMA_50")
        ema200_col = _find_col(df, "EMA_200")

        if not all([ema20_col, ema50_col, ema200_col]):
            return "indeterminate"

        ema20 = row[ema20_col]
        ema50 = row[ema50_col]
        ema200 = row[ema200_col]

        if pd.isna(ema20) or pd.isna(ema50) or pd.isna(ema200):
            return "indeterminate"

        if close > ema20 > ema50 > ema200:
            return "full_bullish_stack"
        elif close < ema20 < ema50 < ema200:
            return "full_bearish_stack"
        elif close > ema200 and ema20 > ema200:
            return "above_200_mixed"
        elif close < ema200:
            return "below_200_bearish"
        else:
            return "mixed"
    except Exception as exc:
        logger.debug(f"[technical_calculator] get_ema_alignment: {exc}")
        return "indeterminate"


def _find_col(df: pd.DataFrame, prefix: str) -> str | None:
    """Find first column matching prefix (case-insensitive)."""
    for col in df.columns:
        if col.upper().startswith(prefix.upper()):
            return col
    return None


def compute_fibonacci_levels(df: pd.DataFrame, lookback: int = 252) -> dict[str, float]:
    """
    Compute Fibonacci retracement levels from the dominant swing (high/low) over lookback bars.
    """
    try:
        recent = df.tail(lookback)
        swing_high = float(recent["High"].max())
        swing_low = float(recent["Low"].min())
        diff = swing_high - swing_low
        return {
            "swing_high": round(swing_high, 2),
            "swing_low": round(swing_low, 2),
            "fib_0": round(swing_high, 2),
            "fib_236": round(swing_high - 0.236 * diff, 2),
            "fib_382": round(swing_high - 0.382 * diff, 2),
            "fib_500": round(swing_high - 0.500 * diff, 2),
            "fib_618": round(swing_high - 0.618 * diff, 2),
            "fib_786": round(swing_high - 0.786 * diff, 2),
            "fib_100": round(swing_low, 2),
        }
    except Exception as exc:
        logger.debug(f"[technical_calculator] compute_fibonacci_levels: {exc}")
        return {}


def compute_support_resistance(df: pd.DataFrame, n_levels: int = 3) -> dict[str, list[float]]:
    """
    Identify key support and resistance levels using local min/max pivots.
    """
    try:
        close = df["Close"].dropna().values
        high = df["High"].dropna().values
        low = df["Low"].dropna().values

        window = 10
        support_levels = []
        resistance_levels = []

        for i in range(window, len(low) - window):
            if low[i] == min(low[i - window: i + window + 1]):
                support_levels.append(float(low[i]))

        for i in range(window, len(high) - window):
            if high[i] == max(high[i - window: i + window + 1]):
                resistance_levels.append(float(high[i]))

        current_price = float(close[-1])

        # Filter: supports below current price, resistances above
        support_levels = sorted(
            [s for s in support_levels if s < current_price],
            reverse=True,
        )[:n_levels]
        resistance_levels = sorted(
            [r for r in resistance_levels if r > current_price],
        )[:n_levels]

        # Deduplicate levels within 2% of each other
        def dedup(levels: list[float], tol: float = 0.02) -> list[float]:
            if not levels:
                return []
            result = [levels[0]]
            for lv in levels[1:]:
                if all(abs(lv - r) / max(abs(r), 1e-6) > tol for r in result):
                    result.append(lv)
            return result

        return {
            "support": [round(s, 2) for s in dedup(support_levels)],
            "resistance": [round(r, 2) for r in dedup(resistance_levels)],
        }
    except Exception as exc:
        logger.debug(f"[technical_calculator] compute_support_resistance: {exc}")
        return {"support": [], "resistance": []}


def compute_trend_channel(df: pd.DataFrame) -> dict[str, float]:
    """
    Compute linear regression trend channel using scipy.
    Returns slope, intercept, r_squared, upper_channel, lower_channel (last bar).
    """
    try:
        close = df["Close"].dropna()
        x = np.arange(len(close))
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, close.values)

        fitted = slope * x + intercept
        residuals = close.values - fitted
        std_dev = float(np.std(residuals))

        last_fitted = float(fitted[-1])
        return {
            "slope": round(float(slope), 4),
            "intercept": round(float(intercept), 2),
            "r_squared": round(float(r_value ** 2), 4),
            "upper_channel": round(last_fitted + 2 * std_dev, 2),
            "lower_channel": round(last_fitted - 2 * std_dev, 2),
            "fitted_last": round(last_fitted, 2),
        }
    except Exception as exc:
        logger.debug(f"[technical_calculator] compute_trend_channel: {exc}")
        return {}


def get_series(df: pd.DataFrame, col_prefix: str, n: int = 60) -> list[float]:
    """
    Extract last *n* values from a DataFrame column (by prefix match).
    Returns a list of floats, NaN replaced with 0.0.
    """
    col = _find_col(df, col_prefix)
    if col is None:
        return [0.0] * n
    try:
        series = df[col].tail(n).fillna(0.0)
        return [round(float(v), 4) for v in series]
    except Exception:
        return [0.0] * n


def get_rsi_series(df: pd.DataFrame, n: int = 60) -> list[float]:
    return get_series(df, "RSI_14", n)


def get_macd_series(df: pd.DataFrame, n: int = 60) -> tuple[list[float], list[float]]:
    """Return (macd_line, signal_line) each of length n."""
    macd = get_series(df, "MACD_12_26_9", n)
    signal = get_series(df, "MACDs_12_26_9", n)
    return macd, signal


def get_bb_series(df: pd.DataFrame, n: int = 60) -> tuple[list[float], list[float]]:
    """Return (upper_band, lower_band)."""
    upper = get_series(df, "BBU_20_2.0", n)
    lower = get_series(df, "BBL_20_2.0", n)
    return upper, lower


def determine_trend(df: pd.DataFrame, timeframe: str = "daily") -> str:
    """
    Determine trend direction from price vs EMAs and slope.
    Returns: "strong_uptrend" | "uptrend" | "sideways" | "downtrend" | "strong_downtrend"
    """
    try:
        if df.empty or len(df) < 20:
            return "indeterminate"

        close = float(df["Close"].iloc[-1])
        ema20_col = _find_col(df, "EMA_20")
        ema50_col = _find_col(df, "EMA_50")
        ema200_col = _find_col(df, "EMA_200")

        ema20 = float(df[ema20_col].iloc[-1]) if ema20_col else None
        ema50 = float(df[ema50_col].iloc[-1]) if ema50_col else None
        ema200 = float(df[ema200_col].iloc[-1]) if ema200_col else None

        # Trend channel slope
        channel = compute_trend_channel(df)
        slope = channel.get("slope", 0)
        r2 = channel.get("r_squared", 0)

        # Slope as % of price
        slope_pct = slope / close * 100 if close else 0

        if ema20 and ema50 and ema200:
            if close > ema20 > ema50 > ema200 and slope_pct > 0.05:
                return "strong_uptrend"
            elif close > ema50 > ema200 and slope_pct > 0:
                return "uptrend"
            elif close < ema20 < ema50 < ema200 and slope_pct < -0.05:
                return "strong_downtrend"
            elif close < ema50 < ema200 and slope_pct < 0:
                return "downtrend"
            else:
                return "sideways"
        else:
            if slope_pct > 0.1:
                return "uptrend"
            elif slope_pct < -0.1:
                return "downtrend"
            return "sideways"
    except Exception as exc:
        logger.debug(f"[technical_calculator] determine_trend: {exc}")
        return "indeterminate"
