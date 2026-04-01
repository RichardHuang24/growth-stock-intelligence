"""
LangSmith observability setup.
- Enables LANGCHAIN_TRACING_V2 at startup
- Provides get_traceable_decorator() for @traceable wrapping of agent nodes
- Logs token cost per run via cost_tracker
"""
from __future__ import annotations

import os
from loguru import logger


def setup_langsmith() -> None:
    """
    Enable LangSmith tracing if LANGCHAIN_API_KEY is configured.
    Call this once at application startup (before any LLM calls).
    """
    api_key = os.getenv("LANGCHAIN_API_KEY", "")
    project = os.getenv("LANGCHAIN_PROJECT", "growth-stock-intelligence")

    if api_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_PROJECT"] = project
        os.environ["LANGCHAIN_ENDPOINT"] = os.getenv(
            "LANGCHAIN_ENDPOINT", "https://api.smith.langchain.com"
        )
        logger.info(f"[LangSmith] Tracing enabled — project: {project}")
    else:
        os.environ["LANGCHAIN_TRACING_V2"] = "false"
        logger.info("[LangSmith] No LANGCHAIN_API_KEY — tracing disabled")


def traceable(name: str, tags: list[str] | None = None):
    """
    Decorator factory: wraps a function with LangSmith @traceable if tracing
    is enabled, otherwise returns the function unchanged.

    Usage:
        @traceable("MacroAgent", tags=["layer1"])
        def macro_node(state): ...
    """
    try:
        from langsmith import traceable as _ls_traceable

        def decorator(fn):
            return _ls_traceable(name=name, tags=tags or [])(fn)

        return decorator
    except ImportError:
        # langsmith not installed — no-op
        def decorator(fn):
            return fn

        return decorator


def log_run_cost(run_id: str) -> None:
    """
    After a full analysis run, fetch the run cost from LangSmith and log it.
    No-op if tracing is disabled or run_id not found.
    """
    if os.getenv("LANGCHAIN_TRACING_V2") != "true":
        return

    try:
        from utils.cost_tracker import get_run_cost

        cost_info = get_run_cost(run_id)
        if cost_info:
            logger.info(
                f"[LangSmith] run_id={run_id}  "
                f"total_tokens={cost_info.get('total_tokens', 0):,}  "
                f"cost_usd=${cost_info.get('cost_usd', 0):.4f}  "
                f"duration={cost_info.get('duration_s', 0):.0f}s"
            )
    except Exception as exc:
        logger.debug(f"[LangSmith] Cost fetch skipped: {exc}")
