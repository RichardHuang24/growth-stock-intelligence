"""
FastAPI backend for Growth Stock Intelligence.
Provides REST endpoints + SSE streaming for the analysis pipeline.
"""
from __future__ import annotations

import asyncio
import datetime
import json
import os
import uuid
from pathlib import Path
from typing import AsyncIterator, Optional

# Load .env from the project root (two levels up from this file: backend/api/main.py)
from dotenv import load_dotenv
_env_path = Path(__file__).parent.parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)
else:
    load_dotenv()  # fallback to current dir

import yaml
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from agents.graph import build_graph
from models.state import AnalysisState


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Growth Stock Intelligence API",
    version="1.0.0",
    description="AI-powered growth stock analysis pipeline",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage (production: use Redis / database)
_latest_state: Optional[AnalysisState] = None
_last_run_time: Optional[str] = None
_scheduler: Optional[AsyncIOScheduler] = None
_graph = None


# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------

def _config_path() -> str:
    return os.getenv(
        "WATCHLIST_CONFIG_PATH",
        str(Path(__file__).parent.parent / "config" / "watchlist.yaml"),
    )


def _load_config() -> dict:
    with open(_config_path()) as f:
        return yaml.safe_load(f)


def _save_config(config: dict) -> None:
    with open(_config_path(), "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)


def _get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


# ---------------------------------------------------------------------------
# Analysis runner
# ---------------------------------------------------------------------------

async def _run_analysis(
    mode: str = "full",
    target_symbol: Optional[str] = None,
) -> AsyncIterator[dict]:
    """
    Run the analysis pipeline and yield SSE events as each stage completes.
    """
    global _latest_state, _last_run_time

    config_id = str(uuid.uuid4())[:8]
    thread_id = f"run-{datetime.date.today().isoformat()}-{config_id}"

    initial_state = AnalysisState(
        watchlist=[],
        mode=mode,
        target_symbol=target_symbol,
    )

    yield {"event": "start", "run_id": thread_id, "mode": mode}

    graph = _get_graph()
    graph_config = {"configurable": {"thread_id": thread_id}}

    # Track which agents we've already emitted events for
    _emitted: set[str] = set()

    try:
        # Stream graph execution — "values" mode yields full state after each node
        async for event in graph.astream(
            initial_state,
            config=graph_config,
            stream_mode="values",
        ):
            # Normalise: event may be an AnalysisState or a plain dict
            if isinstance(event, dict):
                try:
                    node_state = AnalysisState(**event)
                except Exception:
                    continue
            elif hasattr(event, "macro_output"):
                node_state = event
            else:
                continue

            # Emit SSE events once per agent as outputs appear
            if node_state.macro_output and "macro" not in _emitted:
                _emitted.add("macro")
                yield {"event": "agent_complete", "agent": "macro", "status": "ok"}
            if node_state.sector_output and "sector" not in _emitted:
                _emitted.add("sector")
                yield {"event": "agent_complete", "agent": "sector", "status": "ok"}
            if node_state.fundamental_outputs and "fundamental" not in _emitted:
                _emitted.add("fundamental")
                yield {"event": "agent_complete", "agent": "fundamental", "status": "ok"}
            if node_state.sa_output and "sa" not in _emitted:
                _emitted.add("sa")
                yield {"event": "agent_complete", "agent": "sa", "status": "ok"}
            if node_state.technical_outputs and "technical" not in _emitted:
                _emitted.add("technical")
                yield {"event": "agent_complete", "agent": "technical", "status": "ok"}
            if node_state.synthesis_outputs and "synthesis" not in _emitted:
                _emitted.add("synthesis")
                yield {"event": "agent_complete", "agent": "synthesis", "status": "ok"}
            if node_state.weekly_report_markdown:
                _latest_state = node_state

        # Get final state
        final_state = graph.get_state(graph_config)
        if final_state and final_state.values:
            _latest_state = final_state.values
            if hasattr(_latest_state, "model_dump"):
                pass
            elif isinstance(_latest_state, dict):
                _latest_state = AnalysisState(**_latest_state)

        _last_run_time = datetime.datetime.now().isoformat()

        report_id = datetime.date.today().isoformat()
        yield {"event": "complete", "report_id": report_id, "run_id": thread_id}
        logger.info(f"[API] Analysis complete for run {thread_id}")

    except Exception as exc:
        logger.error(f"[API] Analysis error: {exc}")
        yield {"event": "error", "message": str(exc), "run_id": thread_id}


async def _run_analysis_simple(
    mode: str = "full",
    target_symbol: Optional[str] = None,
) -> AnalysisState:
    """
    Run analysis synchronously (for non-SSE endpoints).
    """
    global _latest_state, _last_run_time

    config_id = str(uuid.uuid4())[:8]
    thread_id = f"run-{datetime.date.today().isoformat()}-{config_id}"

    initial_state = AnalysisState(
        watchlist=[],
        mode=mode,
        target_symbol=target_symbol,
    )

    graph = _get_graph()
    graph_config = {"configurable": {"thread_id": thread_id}}

    result = await graph.ainvoke(initial_state, config=graph_config)

    if isinstance(result, dict):
        _latest_state = AnalysisState(**result)
    else:
        _latest_state = result

    _last_run_time = datetime.datetime.now().isoformat()
    return _latest_state


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

async def _scheduled_weekly_run():
    logger.info("[Scheduler] Running scheduled weekly analysis")
    await _run_analysis_simple(mode="full")


def _setup_scheduler():
    global _scheduler
    try:
        config = _load_config()
        settings = config.get("settings", {})
        run_day = settings.get("weekly_run_day", "saturday")
        run_time = settings.get("weekly_run_time", "09:00")
        run_tz = settings.get("weekly_run_timezone", "America/New_York")
        hour, minute = run_time.split(":")

        day_of_week_map = {
            "monday": "mon", "tuesday": "tue", "wednesday": "wed",
            "thursday": "thu", "friday": "fri", "saturday": "sat", "sunday": "sun",
        }
        dow = day_of_week_map.get(run_day.lower(), "sat")

        _scheduler = AsyncIOScheduler(timezone=run_tz)
        _scheduler.add_job(
            _scheduled_weekly_run,
            CronTrigger(day_of_week=dow, hour=int(hour), minute=int(minute), timezone=run_tz),
            id="weekly_analysis",
            replace_existing=True,
        )
        _scheduler.start()
        logger.info(f"[Scheduler] Scheduled weekly run: {run_day} at {run_time} {run_tz}")
    except Exception as exc:
        logger.error(f"[Scheduler] Setup failed: {exc}")


@app.on_event("startup")
async def startup():
    _setup_scheduler()
    logger.info("[API] Growth Stock Intelligence API started")


@app.on_event("shutdown")
async def shutdown():
    if _scheduler and _scheduler.running:
        _scheduler.shutdown()
    logger.info("[API] Shutdown complete")


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.datetime.now().isoformat(),
        "version": "1.0.0",
        "has_latest_state": _latest_state is not None,
    }


@app.post("/api/analyze")
async def run_full_analysis():
    """
    Run full watchlist analysis with SSE streaming.
    """
    async def event_stream():
        async for event in _run_analysis(mode="full"):
            yield json.dumps(event)

    return EventSourceResponse(event_stream())


@app.post("/api/analyze/{symbol}")
async def run_single_analysis(symbol: str):
    """
    Run single-stock analysis with SSE streaming.
    """
    symbol = symbol.upper()

    async def event_stream():
        async for event in _run_analysis(mode="single", target_symbol=symbol):
            yield json.dumps(event)

    return EventSourceResponse(event_stream())


@app.get("/api/report/latest")
async def get_latest_report():
    """Return the latest weekly report as markdown."""
    if not _latest_state:
        raise HTTPException(status_code=404, detail="No report available yet")
    return {
        "report_id": datetime.date.today().isoformat(),
        "generated_at": _last_run_time,
        "markdown": _latest_state.weekly_report_markdown,
        "watchlist": _latest_state.watchlist,
        "error_count": len(_latest_state.error_log),
    }


@app.get("/api/stock/{symbol}")
async def get_stock_analysis(symbol: str):
    """Return the latest analysis for a single stock."""
    symbol = symbol.upper()
    if not _latest_state:
        raise HTTPException(status_code=404, detail="No analysis available yet")

    synthesis = _latest_state.synthesis_outputs.get(symbol)
    if not synthesis:
        raise HTTPException(status_code=404, detail=f"No analysis for {symbol}")

    return {
        "symbol": symbol,
        "generated_at": _last_run_time,
        "synthesis": synthesis.model_dump() if hasattr(synthesis, "model_dump") else synthesis,
        "fundamental": (
            _latest_state.fundamental_outputs[symbol].model_dump()
            if symbol in _latest_state.fundamental_outputs else None
        ),
        "technical": (
            _latest_state.technical_outputs[symbol].model_dump()
            if symbol in _latest_state.technical_outputs else None
        ),
        "macro_environment": (
            _latest_state.macro_output.environment if _latest_state.macro_output else None
        ),
        "errors": _latest_state.error_log,
    }


@app.get("/api/watchlist")
async def get_watchlist():
    """Return the current watchlist configuration."""
    try:
        config = _load_config()
        return config
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not load config: {exc}")


class WatchlistUpdateRequest(BaseModel):
    watchlist: list[dict]
    trusted_analysts: Optional[list[dict]] = None
    settings: Optional[dict] = None


@app.put("/api/watchlist")
async def update_watchlist(body: WatchlistUpdateRequest):
    """Update the watchlist configuration."""
    try:
        config = _load_config()
        config["watchlist"] = body.watchlist
        if body.trusted_analysts is not None:
            config["trusted_analysts"] = body.trusted_analysts
        if body.settings is not None:
            config["settings"] = {**config.get("settings", {}), **body.settings}
        _save_config(config)
        return {"status": "ok", "message": "Watchlist updated"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not update config: {exc}")


@app.get("/api/scheduler/status")
async def scheduler_status():
    """Return scheduler status and next/last run times."""
    next_run = None
    if _scheduler and _scheduler.running:
        job = _scheduler.get_job("weekly_analysis")
        if job and job.next_run_time:
            next_run = job.next_run_time.isoformat()

    return {
        "scheduler_running": _scheduler is not None and _scheduler.running,
        "next_run_time": next_run,
        "last_run_time": _last_run_time,
    }


@app.post("/api/scheduler/trigger")
async def trigger_scheduler():
    """Manually trigger the weekly analysis run."""
    asyncio.create_task(_run_analysis_simple(mode="full"))
    return {"status": "triggered", "message": "Weekly analysis started in background"}


@app.get("/api/sa-news")
async def get_sa_news():
    """
    Return latest Seeking Alpha market news items (30 items).
    Uses the /news/list?category=market-news endpoint.
    """
    from tools.sa_tools import get_sa_market_news
    try:
        items = get_sa_market_news(size=30)
        return {
            "fetched_at": datetime.datetime.now().isoformat(),
            "count": len(items),
            "items": items,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"SA news fetch failed: {exc}")


@app.get("/api/news")
async def get_news():
    """
    Return latest general market and technology news from Finnhub.
    Does not require a prior analysis run.
    """
    from tools.finnhub_tools import get_industry_news
    try:
        general = get_industry_news("general")[:20]
        technology = get_industry_news("technology")[:20]
        return {
            "fetched_at": datetime.datetime.now().isoformat(),
            "general": general,
            "technology": technology,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"News fetch failed: {exc}")


@app.get("/api/market")
async def get_live_market():
    """
    Return live market prices for SPY, QQQ, VIX.
    Fetches fresh data from yfinance on every call.
    """
    from tools.yfinance_tools import get_price_history
    try:
        spy_df = get_price_history("SPY", period="5d", interval="1d")
        qqq_df = get_price_history("QQQ", period="5d", interval="1d")
        vix_df = get_price_history("^VIX", period="5d", interval="1d")
        ndx_df = get_price_history("^NDX", period="5d", interval="1d")

        def _pct(df, lookback=2):
            if df.empty or len(df) < lookback:
                return None
            return round((float(df["Close"].iloc[-1]) - float(df["Close"].iloc[-lookback])) / float(df["Close"].iloc[-lookback]) * 100, 2)

        def _last(df):
            return round(float(df["Close"].iloc[-1]), 2) if not df.empty else None

        return {
            "fetched_at": datetime.datetime.now().isoformat(),
            "spy": {"price": _last(spy_df), "change_1d_pct": _pct(spy_df)},
            "qqq": {"price": _last(qqq_df), "change_1d_pct": _pct(qqq_df)},
            "ndx": {"level": _last(ndx_df), "change_1d_pct": _pct(ndx_df)},
            "vix": {"level": _last(vix_df)},
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Market data fetch failed: {exc}")


@app.get("/api/dashboard")
async def get_dashboard():
    """
    Return all data needed for the dashboard in a single call.
    """
    if not _latest_state:
        raise HTTPException(status_code=404, detail="No analysis available yet. Run analysis first.")

    watchlist_cards = []
    for symbol in _latest_state.watchlist:
        synthesis = _latest_state.synthesis_outputs.get(symbol)
        technical = _latest_state.technical_outputs.get(symbol)
        fundamental = _latest_state.fundamental_outputs.get(symbol)
        sa = _latest_state.sa_output

        card = {
            "symbol": symbol,
            "company_name": synthesis.company_name if synthesis else symbol,
            "action": synthesis.action if synthesis else "HOLD",
            "conviction": synthesis.conviction if synthesis else "low",
            "entry_zone": synthesis.entry_zone if synthesis else "N/A",
            "stop_loss": synthesis.stop_loss if synthesis else "N/A",
            "six_month_target": synthesis.six_month_target if synthesis else "N/A",
            "thesis_summary": synthesis.thesis_summary if synthesis else "",
            "current_price": technical.close_series[-1] if technical and technical.close_series else None,
            "primary_trend": technical.primary_trend if technical else "unknown",
            "rsi": technical.rsi if technical else None,
            "sa_rating": sa.watchlist_ratings.get(symbol) if sa else None,
        }
        watchlist_cards.append(card)

    return {
        "generated_at": _last_run_time,
        "macro": _latest_state.macro_output.model_dump() if _latest_state.macro_output else None,
        "sector": _latest_state.sector_output.model_dump() if _latest_state.sector_output else None,
        "sa_highlights": {
            "analyst_consensus": _latest_state.sa_output.analyst_consensus if _latest_state.sa_output else "",
            "strong_buy_picks": _latest_state.sa_output.strong_buy_picks if _latest_state.sa_output else [],
            "new_candidates": _latest_state.sa_output.new_candidates if _latest_state.sa_output else [],
            "rating_changes": _latest_state.sa_output.rating_changes if _latest_state.sa_output else [],
            "watchlist_ratings": _latest_state.sa_output.watchlist_ratings if _latest_state.sa_output else {},
            "watchlist_thesis_updates": _latest_state.sa_output.watchlist_thesis_updates if _latest_state.sa_output else {},
        },
        "watchlist_cards": watchlist_cards,
    }
