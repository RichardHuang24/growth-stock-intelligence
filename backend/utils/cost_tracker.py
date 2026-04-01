"""
Token usage and cost estimation per LangSmith run.

Pricing (as of 2026):
  GPT-4o-mini:  input $0.15/1M tokens,  output $0.60/1M tokens
  GPT-4o:       input $2.50/1M tokens,  output $10.00/1M tokens
  Claude Sonnet: input $3.00/1M tokens, output $15.00/1M tokens
"""
from __future__ import annotations

import os
from loguru import logger

# Per-model pricing (USD per 1M tokens)
_PRICING: dict[str, dict[str, float]] = {
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-sonnet-4-5": {"input": 3.00, "output": 15.00},
    "default": {"input": 0.15, "output": 0.60},  # fallback = gpt-4o-mini
}


def estimate_cost(input_tokens: int, output_tokens: int, model: str = "gpt-4o-mini") -> float:
    """Return estimated USD cost for a given token usage."""
    pricing = _PRICING.get(model, _PRICING["default"])
    cost = (input_tokens / 1_000_000) * pricing["input"] + (output_tokens / 1_000_000) * pricing["output"]
    return round(cost, 6)


def get_run_cost(run_id: str) -> dict:
    """
    Fetch token usage and cost for a LangSmith run_id.
    Returns a dict: { total_tokens, input_tokens, output_tokens, cost_usd, duration_s, model }

    Falls back to an empty dict if LangSmith is unreachable or the run is not found.
    """
    api_key = os.getenv("LANGCHAIN_API_KEY", "")
    if not api_key:
        return {}

    try:
        from langsmith import Client as LSClient

        client = LSClient(api_key=api_key)
        run = client.read_run(run_id)
        if run is None:
            return {}

        usage = getattr(run, "total_tokens", None) or {}
        if isinstance(usage, dict):
            input_tokens = usage.get("prompt_tokens", usage.get("input_tokens", 0))
            output_tokens = usage.get("completion_tokens", usage.get("output_tokens", 0))
            total_tokens = input_tokens + output_tokens
        else:
            input_tokens = getattr(run, "prompt_tokens", 0) or 0
            output_tokens = getattr(run, "completion_tokens", 0) or 0
            total_tokens = input_tokens + output_tokens

        model = getattr(run, "extra", {}).get("metadata", {}).get("model", "gpt-4o-mini")
        cost_usd = estimate_cost(input_tokens, output_tokens, model)

        start = run.start_time
        end = run.end_time
        duration_s = (end - start).total_seconds() if start and end else 0

        return {
            "run_id": run_id,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "cost_usd": cost_usd,
            "duration_s": duration_s,
        }

    except Exception as exc:
        logger.debug(f"[CostTracker] Could not fetch run {run_id}: {exc}")
        return {}
