"""
FastAPI backend for Growth Stock Intelligence.
Provides REST endpoints + SSE streaming for the analysis pipeline.

Task 1 additions:
  - POST /api/analyze          body: { ticker?, mode: "full"|"quick" }  (quick skips SA agent)
  - GET  /api/analyze/{ticker}/status  SSE per-ticker run status
  - GET  /api/backtest/{ticker}        stub (implemented in Task 4)
  - POST /api/chat                     stub (implemented in Task 6)
"""
from __future__ import annotations

import asyncio
import datetime
import json
import os
import uuid
from pathlib import Path
from typing import AsyncIterator, Optional

# Load .env from the project root (two levels up from backend/api/main.py)
from dotenv import load_dotenv
_env_path = Path(__file__).parent.parent.parent / ".env"
if _env_path.exists():
    load_dotenv(_env_path)
else:
    load_dotenv()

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
from core.observability import setup_langsmith, log_run_cost


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Growth Stock Intelligence API",
    version="2.0.0",
    description=(
        "AI-powered growth stock analysis pipeline — 6-agent LangGraph system "
        "with macro, sector, fundamental, Seeking Alpha, technical, and synthesis agents. "
        "Includes RAG chatbot (Task 6) and backtesting (Task 4)."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-memory store (production: Redis)
# ---------------------------------------------------------------------------

_latest_state: Optional[AnalysisState] = None
_last_run_time: Optional[str] = None
_scheduler: Optional[AsyncIOScheduler] = None
_graph = None

# Per-ticker run status for /api/analyze/{ticker}/status SSE
# { ticker: { "run_id": str, "status": str, "agents_done": list, "started_at": str } }
_ticker_run_status: dict[str, dict] = {}

# Chat session history: { session_id: [{"role": "user"|"assistant", "content": str}] }
_chat_sessions: dict[str, list[dict]] = {}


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
# Analysis runner (SSE streaming)
# ---------------------------------------------------------------------------

async def _run_analysis(
    mode: str = "full",
    target_symbol: Optional[str] = None,
) -> AsyncIterator[dict]:
    """
    Run the full (or quick) analysis pipeline and yield SSE events per agent.
    quick mode: skips SA agent, runs macro + sector + fundamental + technical + synthesis.
    """
    global _latest_state, _last_run_time

    config_id = str(uuid.uuid4())[:8]
    thread_id = f"run-{datetime.date.today().isoformat()}-{config_id}"
    started_at = datetime.datetime.now()

    # Update per-ticker status if single-stock run
    if target_symbol:
        _ticker_run_status[target_symbol] = {
            "run_id": thread_id,
            "status": "running",
            "agents_done": [],
            "started_at": started_at.isoformat(),
        }

    initial_state = AnalysisState(
        watchlist=[],
        mode=mode,
        target_symbol=target_symbol,
    )

    yield {"event": "start", "run_id": thread_id, "mode": mode}

    graph = _get_graph()
    graph_config = {"configurable": {"thread_id": thread_id}}
    _emitted: set[str] = set()

    try:
        async for event in graph.astream(
            initial_state,
            config=graph_config,
            stream_mode="values",
        ):
            if isinstance(event, dict):
                try:
                    node_state = AnalysisState(**event)
                except Exception:
                    continue
            elif hasattr(event, "macro_output"):
                node_state = event
            else:
                continue

            def _emit_agent(key: str, agent: str):
                if key not in _emitted:
                    _emitted.add(key)
                    elapsed_ms = int((datetime.datetime.now() - started_at).total_seconds() * 1000)
                    if target_symbol:
                        _ticker_run_status.setdefault(target_symbol, {}).setdefault("agents_done", []).append(agent)
                    return {"event": "agent_complete", "agent": agent, "status": "done", "elapsed_ms": elapsed_ms}
                return None

            for check, key, agent in [
                (node_state.macro_output, "macro", "macro"),
                (node_state.sector_output, "sector", "sector"),
                (node_state.fundamental_outputs, "fundamental", "fundamental"),
                (node_state.sa_output, "sa", "sa"),
                (node_state.technical_outputs, "technical", "technical"),
                (node_state.synthesis_outputs, "synthesis", "synthesis"),
            ]:
                # Skip SA event entirely in quick mode
                if key == "sa" and mode == "quick":
                    continue
                if check:
                    ev = _emit_agent(key, agent)
                    if ev:
                        yield ev

            if node_state.weekly_report_markdown:
                _latest_state = node_state

        # Finalise
        final_state = graph.get_state(graph_config)
        if final_state and final_state.values:
            fs = final_state.values
            _latest_state = AnalysisState(**fs) if isinstance(fs, dict) else fs

        _last_run_time = datetime.datetime.now().isoformat()

        if target_symbol:
            _ticker_run_status[target_symbol]["status"] = "complete"

        # ── Task 5: Auto-ingest into ChromaDB after every completed run ──────
        if _latest_state:
            asyncio.create_task(_ingest_async(_latest_state))

        report_id = datetime.date.today().isoformat()
        yield {"event": "complete", "report_id": report_id, "run_id": thread_id}
        logger.info(f"[API] Analysis complete — run_id={thread_id} mode={mode}")

        # Log LangSmith cost
        log_run_cost(thread_id)

    except Exception as exc:
        logger.error(f"[API] Analysis error: {exc}")
        if target_symbol:
            _ticker_run_status[target_symbol]["status"] = "error"
        yield {"event": "error", "message": str(exc), "run_id": thread_id}


async def _run_analysis_simple(
    mode: str = "full",
    target_symbol: Optional[str] = None,
) -> AnalysisState:
    """Run analysis non-SSE (background / scheduler)."""
    global _latest_state, _last_run_time

    config_id = str(uuid.uuid4())[:8]
    thread_id = f"run-{datetime.date.today().isoformat()}-{config_id}"
    initial_state = AnalysisState(watchlist=[], mode=mode, target_symbol=target_symbol)

    graph = _get_graph()
    graph_config = {"configurable": {"thread_id": thread_id}}
    result = await graph.ainvoke(initial_state, config=graph_config)

    _latest_state = AnalysisState(**result) if isinstance(result, dict) else result
    _last_run_time = datetime.datetime.now().isoformat()
    log_run_cost(thread_id)
    # Auto-ingest into ChromaDB
    if _latest_state:
        asyncio.create_task(_ingest_async(_latest_state))
    return _latest_state


async def _ingest_async(state: AnalysisState) -> None:
    """Run RAG ingestion in background without blocking the response stream."""
    try:
        from rag.ingestion import ingest_analysis_report
        loop = asyncio.get_event_loop()
        count = await loop.run_in_executor(None, ingest_analysis_report, state)
        logger.info(f"[API] RAG ingestion complete — {count} documents stored")
    except Exception as exc:
        logger.warning(f"[API] RAG ingestion skipped: {exc}")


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
        day_map = {
            "monday": "mon", "tuesday": "tue", "wednesday": "wed",
            "thursday": "thu", "friday": "fri", "saturday": "sat", "sunday": "sun",
        }
        dow = day_map.get(run_day.lower(), "sat")
        _scheduler = AsyncIOScheduler(timezone=run_tz)
        _scheduler.add_job(
            _scheduled_weekly_run,
            CronTrigger(day_of_week=dow, hour=int(hour), minute=int(minute), timezone=run_tz),
            id="weekly_analysis",
            replace_existing=True,
        )
        _scheduler.start()
        logger.info(f"[Scheduler] Scheduled: {run_day} at {run_time} {run_tz}")
    except Exception as exc:
        logger.error(f"[Scheduler] Setup failed: {exc}")


@app.on_event("startup")
async def startup():
    setup_langsmith()          # Task 3: enable LangSmith tracing
    _setup_scheduler()
    logger.info("[API] Growth Stock Intelligence API v2 started")


@app.on_event("shutdown")
async def shutdown():
    if _scheduler and _scheduler.running:
        _scheduler.shutdown()
    logger.info("[API] Shutdown complete")


# ---------------------------------------------------------------------------
# Task 1 — Request / Response models
# ---------------------------------------------------------------------------

class AnalyzeRequest(BaseModel):
    ticker: Optional[str] = None        # if set, single-stock mode
    mode: str = "full"                  # "full" | "quick"


class ChatRequest(BaseModel):
    message: str
    session_id: str
    ticker_context: Optional[str] = None


class WatchlistUpdateRequest(BaseModel):
    watchlist: list[dict]
    trusted_analysts: Optional[list[dict]] = None
    settings: Optional[dict] = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health", tags=["System"])
async def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.datetime.now().isoformat(),
        "version": "2.0.0",
        "has_latest_state": _latest_state is not None,
        "last_run_time": _last_run_time,
    }


# ── POST /api/analyze ──────────────────────────────────────────────────────

@app.post("/api/analyze", tags=["Analysis"])
async def run_full_analysis(body: AnalyzeRequest = Body(default=AnalyzeRequest())):
    """
    Run watchlist analysis with SSE streaming.

    - `mode=full` (default): all 6 agents — Macro, Sector, Fundamental, SA, Technical, Synthesis
    - `mode=quick`: skips SA agent — faster, no Seeking Alpha step
    - `ticker`: if provided, runs single-stock analysis
    """
    mode = body.mode if body.mode in ("full", "quick") else "full"
    target = body.ticker.upper() if body.ticker else None

    async def event_stream():
        async for event in _run_analysis(mode=mode, target_symbol=target):
            yield json.dumps(event)

    return EventSourceResponse(event_stream())


# ── GET /api/analyze/{ticker}/status ──────────────────────────────────────

@app.get("/api/analyze/{ticker}/status", tags=["Analysis"])
async def ticker_analysis_status(ticker: str):
    """
    SSE endpoint streaming live status for a running single-stock analysis.
    Yields one JSON event per agent as it completes:
      {"agent": "macro", "status": "done", "elapsed_ms": 4200}
    """
    ticker = ticker.upper()

    async def status_stream():
        # If there's already a completed/running status for this ticker, stream it
        prev = _ticker_run_status.get(ticker)
        if prev:
            for agent in prev.get("agents_done", []):
                yield json.dumps({"agent": agent, "status": "done", "elapsed_ms": 0})
            if prev.get("status") in ("complete", "error"):
                yield json.dumps({"event": prev["status"], "run_id": prev["run_id"]})
                return

        # Otherwise kick off a fresh single-stock run and stream it
        async for event in _run_analysis(mode="full", target_symbol=ticker):
            yield json.dumps(event)
            await asyncio.sleep(0)

    return EventSourceResponse(status_stream())


# ── POST /api/analyze/{symbol} (existing single-stock shortcut) ───────────

@app.post("/api/analyze/{symbol}", tags=["Analysis"])
async def run_single_analysis(symbol: str):
    """Single-stock analysis (shortcut — equivalent to POST /analyze with ticker=SYMBOL)."""
    symbol = symbol.upper()

    async def event_stream():
        async for event in _run_analysis(mode="full", target_symbol=symbol):
            yield json.dumps(event)

    return EventSourceResponse(event_stream())


# ── GET /api/backtest/{ticker} ────────────────────────────────────────────

@app.get("/api/backtest/{ticker}", tags=["Backtest"])
async def get_backtest(ticker: str):
    """
    Run a 30-day rule-based backtest for the given ticker.
    Implemented fully in Task 4. Returns a stub until then.
    """
    ticker = ticker.upper()
    try:
        # Task 4 will replace this import with the real module
        from evaluation.backtest import run_backtest  # type: ignore
        result = run_backtest(ticker, period_days=30)
        return result
    except ImportError:
        # Task 4 not yet implemented — return informative stub
        return JSONResponse(
            status_code=501,
            content={
                "error": "Backtest module not yet implemented (Task 4)",
                "ticker": ticker,
                "note": "Will return 30-day signal accuracy, win rate, and avg R/R ratio",
            },
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail={"error": str(exc), "ticker": ticker})


# ── POST /api/chat ────────────────────────────────────────────────────────

@app.post("/api/chat", tags=["Chatbot"])
async def chat(body: ChatRequest):
    """
    RAG-grounded chatbot agent.
    Uses ChromaDB vector store over stored analysis reports (Task 5 + 6).

    Until Task 6 is implemented, returns a context-aware response based on
    the latest in-memory analysis state.
    """
    session_id = body.session_id or str(uuid.uuid4())
    message = body.message.strip()
    ticker_ctx = body.ticker_context.upper() if body.ticker_context else None

    # Store message in session history
    history = _chat_sessions.setdefault(session_id, [])
    history.append({"role": "user", "content": message})

    # Try real chatbot agent (Task 6)
    try:
        from agents.chatbot_agent import chatbot_agent  # type: ignore
        response_text, sources, followups = await chatbot_agent(
            message=message,
            session_id=session_id,
            ticker_context=ticker_ctx,
            history=history,
        )
    except ImportError:
        # Task 6 not yet built — use RAG retrieval + LLM for a grounded response
        response_text, sources, followups = await _chat_rag_response(message, ticker_ctx, history)

    history.append({"role": "assistant", "content": response_text})

    return {
        "response": response_text,
        "sources": sources,
        "session_id": session_id,
        "suggested_followups": followups,
    }


async def _chat_rag_response(
    message: str,
    ticker: Optional[str],
    history: list[dict],
) -> tuple[str, list, list]:
    """
    RAG-grounded chatbot response.
    1. Retrieve relevant chunks from ChromaDB
    2. Build context string
    3. Call GPT-4o-mini with context + conversation history
    Falls back to _chat_fallback if ChromaDB or OpenAI unavailable.
    """
    try:
        from rag.retriever import retrieve_relevant_context
        from rag.context_builder import build_context, extract_source_list
        from tools.llm_utils import call_claude_json

        chunks = await retrieve_relevant_context(query=message, ticker=ticker, top_k=6)

        if not chunks:
            # No stored reports yet — fall back
            return _chat_fallback(message, ticker)

        context_block = build_context(chunks, max_chars=5000)
        source_list   = extract_source_list(chunks)

        # Build conversation history string (last 6 turns)
        history_text = ""
        for turn in history[-6:]:
            role = "User" if turn["role"] == "user" else "Assistant"
            history_text += f"{role}: {turn['content']}\n"

        system_prompt = (
            "You are a professional stock market research assistant with access to a database "
            "of AI-generated analysis reports covering macro environment, sector rotation, "
            "fundamental analysis, technical analysis, and Seeking Alpha intelligence.\n\n"
            "Rules:\n"
            "- Always ground your answer in the retrieved reports shown in the context below\n"
            "- Cite your sources: e.g. 'Based on the NVDA technical analysis from 2026-04-02...'\n"
            "- Be direct and specific — include price levels, percentages, and dates when available\n"
            "- If data is missing, say so and suggest running a fresh analysis\n"
            "- For multi-day outlook questions, synthesise macro + technical + synthesis outputs\n"
            "- Do not hedge every sentence — give a clear directional view\n\n"
            f"{context_block}"
        )

        user_prompt = (
            f"Conversation history:\n{history_text}\n"
            f"Current question: {message}\n\n"
            "Answer the question based on the context above. "
            "Return a JSON object with keys: 'response' (string), 'suggested_followups' (list of 3 strings)."
        )

        result = call_claude_json(system_prompt, user_prompt, temperature=0.3, max_tokens=1024)
        response_text = result.get("response", "")
        followups = result.get("suggested_followups", [
            "What is the macro outlook?",
            "Which stocks are strong buys?",
            "What are the key risks this week?",
        ])

        return response_text, source_list, followups

    except Exception as exc:
        logger.warning(f"[Chat] RAG response failed ({exc}) — falling back to state-based response")
        return _chat_fallback(message, ticker)


def _chat_fallback(message: str, ticker: Optional[str]) -> tuple[str, list, list]:
    """Fallback chatbot response using latest in-memory analysis state."""
    if not _latest_state:
        return (
            "No analysis has been run yet. Please click 'Run Analysis' on the dashboard first, "
            "then I can answer questions grounded in the latest data.",
            [],
            ["Run analysis first", "What stocks are on the watchlist?"],
        )

    parts: list[str] = []
    sources: list[str] = []

    # Macro context
    if _latest_state.macro_output:
        m = _latest_state.macro_output
        parts.append(
            f"Current macro environment: **{m.environment.upper()}**. "
            f"SPY is {m.spy_posture.replace('_', ' ')}, VIX regime: {m.vix_regime}. "
            f"Fed stance: {m.fed_stance}/{m.rate_direction}."
        )
        sources.append(f"Macro analysis ({_last_run_time[:10] if _last_run_time else 'latest'})")

    # Ticker-specific context
    if ticker and _latest_state.synthesis_outputs.get(ticker):
        s = _latest_state.synthesis_outputs[ticker]
        parts.append(
            f"For **{ticker}**: action={s.action}, conviction={s.conviction}. "
            f"{s.thesis_summary}"
        )
        sources.append(f"{ticker} synthesis report")
    elif ticker:
        parts.append(f"{ticker} has not been analysed yet — it may not be on the watchlist.")

    # SA context
    if _latest_state.sa_output:
        parts.append(f"Seeking Alpha consensus: {_latest_state.sa_output.analyst_consensus[:200]}")
        sources.append("Seeking Alpha intelligence")

    response = (
        " ".join(parts) if parts
        else "I have analysis data available. Please ask about the macro environment, "
             "a specific stock, sector rotation, or Seeking Alpha signals."
    )

    followups = [
        "What is the market outlook?",
        "Which stocks are strong buys?",
        "What are the key macro risks?",
    ]
    if ticker:
        followups.insert(0, f"What is the entry zone for {ticker}?")

    return response, sources, followups


# ---------------------------------------------------------------------------
# Existing endpoints (unchanged from v1)
# ---------------------------------------------------------------------------

@app.get("/api/report/latest", tags=["Reports"])
async def get_latest_report():
    if not _latest_state:
        raise HTTPException(status_code=404, detail="No report available yet")
    return {
        "report_id": datetime.date.today().isoformat(),
        "generated_at": _last_run_time,
        "markdown": _latest_state.weekly_report_markdown,
        "watchlist": _latest_state.watchlist,
        "error_count": len(_latest_state.error_log),
    }


@app.get("/api/stock/{symbol}", tags=["Analysis"])
async def get_stock_analysis(symbol: str):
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


@app.get("/api/watchlist", tags=["Watchlist"])
async def get_watchlist():
    try:
        return _load_config()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not load config: {exc}")


@app.put("/api/watchlist", tags=["Watchlist"])
async def update_watchlist(body: WatchlistUpdateRequest):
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


@app.get("/api/scheduler/status", tags=["System"])
async def scheduler_status():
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


@app.post("/api/scheduler/trigger", tags=["System"])
async def trigger_scheduler():
    asyncio.create_task(_run_analysis_simple(mode="full"))
    return {"status": "triggered", "message": "Weekly analysis started in background"}


@app.get("/api/sa-news", tags=["Data"])
async def get_sa_news():
    from tools.sa_tools import get_sa_market_news
    try:
        items = get_sa_market_news(size=30)
        return {"fetched_at": datetime.datetime.now().isoformat(), "count": len(items), "items": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"SA news fetch failed: {exc}")


@app.get("/api/news", tags=["Data"])
async def get_news():
    from tools.finnhub_tools import get_industry_news
    try:
        return {
            "fetched_at": datetime.datetime.now().isoformat(),
            "general": get_industry_news("general")[:20],
            "technology": get_industry_news("technology")[:20],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"News fetch failed: {exc}")


@app.get("/api/market", tags=["Data"])
async def get_live_market():
    from tools.yfinance_tools import get_price_history
    try:
        def _pct(df, lookback=2):
            if df.empty or len(df) < lookback:
                return None
            return round((float(df["Close"].iloc[-1]) - float(df["Close"].iloc[-lookback])) / float(df["Close"].iloc[-lookback]) * 100, 2)

        def _last(df):
            return round(float(df["Close"].iloc[-1]), 2) if not df.empty else None

        spy_df = get_price_history("SPY", period="5d", interval="1d")
        qqq_df = get_price_history("QQQ", period="5d", interval="1d")
        vix_df = get_price_history("^VIX", period="5d", interval="1d")
        ndx_df = get_price_history("^NDX", period="5d", interval="1d")

        return {
            "fetched_at": datetime.datetime.now().isoformat(),
            "spy": {"price": _last(spy_df), "change_1d_pct": _pct(spy_df)},
            "qqq": {"price": _last(qqq_df), "change_1d_pct": _pct(qqq_df)},
            "ndx": {"level": _last(ndx_df), "change_1d_pct": _pct(ndx_df)},
            "vix": {"level": _last(vix_df)},
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Market data fetch failed: {exc}")


@app.get("/api/dashboard", tags=["Data"])
async def get_dashboard():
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
