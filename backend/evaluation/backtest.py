"""
Task 4 — Backtesting Module
============================
Pure rule-based, no LLM calls. Uses pandas-ta indicators only.

Logic (per day D in [today-30 … today-1]):
  1. Fetch 120 days of OHLCV (enough history for EMA200 warm-up) — no lookahead
  2. Slice to rows ≤ D
  3. Compute RSI, MACD, EMA-20/50/200, Bollinger Bands
  4. Apply signal rules → "buy" | "hold" | "sell"
  5. Evaluate D+5 outcome: hit_target | hit_stop | neutral

Output persisted to: data/backtest/{ticker}_{date}.json
"""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path
from typing import Optional

import pandas as pd
from loguru import logger

try:
    import pandas_ta as ta
except ImportError:
    ta = None  # type: ignore


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LOOKFORWARD_DAYS = 5       # evaluate outcome this many trading days after signal
TARGET_PCT       = 0.08    # +8% = hit target
STOP_PCT         = 0.05    # -5% = hit stop
WARMUP_DAYS      = 120     # extra history for indicator warmup (EMA200 needs ≥200 bars ideally)

DATA_DIR = Path(__file__).parent.parent.parent / "data" / "backtest"


# ---------------------------------------------------------------------------
# Signal rules (no LLM)
# ---------------------------------------------------------------------------

def _compute_signal(df_slice: pd.DataFrame) -> dict:
    """
    Apply technical rules to a price slice and return a signal dict.
    Returns: { signal, entry, stop_loss, target, rsi, above_ema200, macd_cross }
    """
    if ta is None or len(df_slice) < 20:
        return {"signal": "hold", "entry": None, "stop_loss": None, "target": None}

    df = df_slice.copy()
    close = df["Close"]
    high  = df["High"]
    low   = df["Low"]

    # Indicators
    df["rsi"]    = ta.rsi(close, length=14)
    df["ema20"]  = ta.ema(close, length=20)
    df["ema50"]  = ta.ema(close, length=50)
    df["ema200"] = ta.ema(close, length=200)

    macd_df = ta.macd(close, fast=12, slow=26, signal=9)
    if macd_df is not None and not macd_df.empty:
        df["macd"]        = macd_df.iloc[:, 0]
        df["macd_signal"] = macd_df.iloc[:, 2]
    else:
        df["macd"] = df["macd_signal"] = float("nan")

    bb_df = ta.bbands(close, length=20, std=2)
    if bb_df is not None and not bb_df.empty:
        df["bb_lower"] = bb_df.iloc[:, 0]
        df["bb_upper"] = bb_df.iloc[:, 2]
    else:
        df["bb_lower"] = df["bb_upper"] = float("nan")

    last       = df.iloc[-1]
    prev       = df.iloc[-2] if len(df) >= 2 else last

    rsi          = float(last["rsi"])        if pd.notna(last["rsi"])    else 50.0
    ema20        = float(last["ema20"])       if pd.notna(last["ema20"])  else None
    ema50        = float(last["ema50"])       if pd.notna(last["ema50"])  else None
    ema200       = float(last["ema200"])      if pd.notna(last["ema200"]) else None
    macd_now     = float(last["macd"])        if pd.notna(last["macd"])   else 0.0
    macd_sig_now = float(last["macd_signal"]) if pd.notna(last["macd_signal"]) else 0.0
    macd_prev    = float(prev["macd"])        if pd.notna(prev["macd"])   else 0.0
    macd_sig_prev= float(prev["macd_signal"]) if pd.notna(prev["macd_signal"]) else 0.0
    entry        = float(last["Close"])
    bb_lower     = float(last["bb_lower"])   if pd.notna(last["bb_lower"]) else None
    bb_upper     = float(last["bb_upper"])   if pd.notna(last["bb_upper"]) else None

    above_ema200 = (ema200 is not None and entry > ema200)
    macd_bull_cross = (macd_now > macd_sig_now) and (macd_prev <= macd_sig_prev)
    macd_bear_cross = (macd_now < macd_sig_now) and (macd_prev >= macd_sig_prev)
    near_bb_lower   = (bb_lower is not None and entry <= bb_lower * 1.02)
    near_bb_upper   = (bb_upper is not None and entry >= bb_upper * 0.98)

    # ── Signal rules ─────────────────────────────────────────────────────────
    # BUY: oversold RSI + any one confirming condition
    #      (above EMA200  OR  MACD bull cross  OR  price near BB lower band)
    if rsi < 38 and (above_ema200 or macd_bull_cross or near_bb_lower):
        signal = "buy"
    # SELL: overbought RSI + any one confirming condition
    elif rsi > 65 and (not above_ema200 or macd_bear_cross or near_bb_upper):
        signal = "sell"
    # HOLD: everything else
    else:
        signal = "hold"

    stop_loss = round(entry * (1 - STOP_PCT), 2)
    target    = round(entry * (1 + TARGET_PCT), 2)

    return {
        "signal":       signal,
        "entry":        round(entry, 2),
        "stop_loss":    stop_loss,
        "target":       target,
        "rsi":          round(rsi, 1),
        "above_ema200": above_ema200,
        "macd_cross":   "bull" if macd_bull_cross else ("bear" if macd_bear_cross else "none"),
    }


# ---------------------------------------------------------------------------
# Outcome evaluator
# ---------------------------------------------------------------------------

def _evaluate_outcome(
    df_full: pd.DataFrame,
    signal_date_idx: int,
    entry: float,
    target: float,
    stop_loss: float,
) -> dict:
    """
    Check days signal_date_idx+1 … signal_date_idx+LOOKFORWARD_DAYS.
    Returns: { outcome, exit_price, exit_date, pnl_pct }
    """
    future_rows = df_full.iloc[signal_date_idx + 1: signal_date_idx + 1 + LOOKFORWARD_DAYS]
    if future_rows.empty:
        return {"outcome": "neutral", "exit_price": entry, "exit_date": None, "pnl_pct": 0.0}

    for _, row in future_rows.iterrows():
        h = float(row["High"])
        l = float(row["Low"])
        c = float(row["Close"])
        date_str = str(row.name)[:10]

        if h >= target:
            pnl = round((target - entry) / entry * 100, 2)
            return {"outcome": "hit_target", "exit_price": target, "exit_date": date_str, "pnl_pct": pnl}
        if l <= stop_loss:
            pnl = round((stop_loss - entry) / entry * 100, 2)
            return {"outcome": "hit_stop", "exit_price": stop_loss, "exit_date": date_str, "pnl_pct": pnl}

    # No target/stop hit — close at last available price
    last_price = float(future_rows.iloc[-1]["Close"])
    last_date  = str(future_rows.index[-1])[:10]
    pnl = round((last_price - entry) / entry * 100, 2)
    return {"outcome": "neutral", "exit_price": last_price, "exit_date": last_date, "pnl_pct": pnl}


# ---------------------------------------------------------------------------
# Main backtest runner
# ---------------------------------------------------------------------------

def run_backtest(ticker: str, period_days: int = 30) -> dict:
    """
    Run a rule-based backtest for `ticker` over the last `period_days` trading days.
    No LLM calls — pure pandas-ta signal rules.

    Returns a summary dict matching the Task 4 spec.
    Persists full trade log to data/backtest/{ticker}_{date}.json
    """
    import yfinance as yf

    ticker = ticker.upper()
    today  = datetime.date.today()
    logger.info(f"[Backtest] Starting {ticker} {period_days}d backtest")

    # ── Fetch data ───────────────────────────────────────────────────────────
    # Extra warmup so EMA200 is valid from day 0 of the test window
    fetch_start = today - datetime.timedelta(days=period_days + WARMUP_DAYS)
    try:
        raw = yf.download(
            ticker,
            start=fetch_start.isoformat(),
            end=today.isoformat(),
            auto_adjust=True,
            progress=False,
        )
    except Exception as exc:
        raise RuntimeError(f"[Backtest] yfinance download failed for {ticker}: {exc}")

    if raw.empty or len(raw) < 20:
        raise RuntimeError(f"[Backtest] Insufficient data for {ticker}")

    # Flatten MultiIndex columns if present (yfinance sometimes returns them)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = [col[0] for col in raw.columns]

    # ── Identify test window indices ─────────────────────────────────────────
    all_dates = raw.index.tolist()
    test_start = today - datetime.timedelta(days=period_days)
    test_indices = [i for i, d in enumerate(all_dates) if d.date() >= test_start]

    if not test_indices:
        raise RuntimeError(f"[Backtest] No data in test window for {ticker}")

    # ── Day-by-day loop ──────────────────────────────────────────────────────
    trade_log: list[dict] = []
    buy_signals = sell_signals = hold_signals = 0

    for loop_idx, abs_idx in enumerate(test_indices):
        d = all_dates[abs_idx]
        day_num = loop_idx + 1

        if day_num % 5 == 0 or day_num == len(test_indices):
            logger.info(f"[Backtest] {ticker} day {day_num}/{len(test_indices)} ({str(d)[:10]})")

        # Slice up to and including day D — no lookahead
        df_slice = raw.iloc[: abs_idx + 1]

        sig = _compute_signal(df_slice)
        signal    = sig["signal"]
        entry     = sig["entry"]
        stop_loss = sig["stop_loss"]
        target    = sig["target"]

        if signal == "buy":
            buy_signals += 1
        elif signal == "sell":
            sell_signals += 1
        else:
            hold_signals += 1

        # Only evaluate outcome for actionable signals (buy or sell)
        outcome_info: dict = {}
        if signal in ("buy", "sell") and entry:
            eval_entry     = entry
            eval_target    = target    if signal == "buy"  else round(entry * (1 - TARGET_PCT), 2)
            eval_stop_loss = stop_loss if signal == "buy"  else round(entry * (1 + STOP_PCT),  2)
            outcome_info = _evaluate_outcome(raw, abs_idx, eval_entry, eval_target, eval_stop_loss)

        trade = {
            "date":         str(d)[:10],
            "signal":       signal,
            "entry":        entry,
            "stop_loss":    stop_loss,
            "target":       target,
            "rsi":          sig.get("rsi"),
            "above_ema200": sig.get("above_ema200"),
            "macd_cross":   sig.get("macd_cross"),
            **outcome_info,
        }
        trade_log.append(trade)

    # ── Compute summary statistics ───────────────────────────────────────────
    actionable = [t for t in trade_log if t["signal"] in ("buy", "sell") and t.get("outcome")]
    wins    = [t for t in actionable if t["outcome"] == "hit_target"]
    losses  = [t for t in actionable if t["outcome"] == "hit_stop"]
    neutral = [t for t in actionable if t["outcome"] == "neutral"]

    win_rate       = round(len(wins) / len(actionable), 3) if actionable else 0.0
    avg_win_pct    = round(sum(t["pnl_pct"] for t in wins) / len(wins), 2)    if wins    else 0.0
    avg_loss_pct   = round(sum(t["pnl_pct"] for t in losses) / len(losses), 2) if losses  else 0.0
    avg_rr_ratio   = round(abs(avg_win_pct / avg_loss_pct), 2) if avg_loss_pct != 0 else 0.0

    signal_accuracy = round((len(wins) + len(neutral) * 0.5) / len(actionable), 3) if actionable else 0.0

    best_trade  = max(actionable, key=lambda t: t.get("pnl_pct", -999)) if actionable else {}
    worst_trade = min(actionable, key=lambda t: t.get("pnl_pct", 999))  if actionable else {}

    summary = {
        "ticker":           ticker,
        "period":           f"{period_days}d",
        "generated_at":     today.isoformat(),
        "test_window_days": len(test_indices),
        "total_signals":    len(trade_log),
        "buy_signals":      buy_signals,
        "sell_signals":     sell_signals,
        "hold_signals":     hold_signals,
        "actionable_signals": len(actionable),
        "wins":             len(wins),
        "losses":           len(losses),
        "neutral":          len(neutral),
        "win_rate":         win_rate,
        "avg_win_pct":      avg_win_pct,
        "avg_loss_pct":     avg_loss_pct,
        "avg_rr_ratio":     avg_rr_ratio,
        "signal_accuracy":  signal_accuracy,
        "best_trade":       best_trade,
        "worst_trade":      worst_trade,
        "trade_log":        trade_log,
    }

    # ── Persist ──────────────────────────────────────────────────────────────
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = DATA_DIR / f"{ticker}_{today.isoformat()}.json"
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)
    logger.info(
        f"[Backtest] {ticker} complete — {len(actionable)} signals, "
        f"win_rate={win_rate:.0%}, avg_rr={avg_rr_ratio:.2f}x — saved to {out_path}"
    )

    return summary
