"""
Shared LLM utility.
- Analysis agents (macro/sector/fundamental/technical/synthesis): OpenAI gpt-4o-mini with JSON mode
- SA article summarisation: OpenAI gpt-4o-mini (fallback from Claude since Anthropic credits unavailable)
"""
from __future__ import annotations

import json
import os
import re
from typing import Any

from openai import OpenAI
from loguru import logger


def _openai_client() -> OpenAI:
    return OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def call_claude_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
    max_tokens: int = 4096,
) -> dict[str, Any]:
    """
    Call gpt-4o-mini with JSON mode and return parsed JSON dict.
    Named call_claude_json for backwards-compat with all agent imports.
    """
    client = _openai_client()

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=temperature,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    raw: str = response.choices[0].message.content or "{}"

    # Strip any accidental markdown fences
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```\s*$", "", raw)
    raw = raw.strip()

    return json.loads(raw)


def summarise_with_llm(title: str, content: str, tickers: list[str]) -> dict[str, Any]:
    """
    Summarise a Seeking Alpha article into structured bullets.
    Uses gpt-4o-mini (OpenAI) since Anthropic credits unavailable.
    """
    client = _openai_client()

    system = (
        "You are a financial research analyst. Summarise the given article into structured JSON. "
        "Return JSON only with keys: rating (Strong Buy/Buy/Hold/Sell/Not Rated), "
        "thesis_bullets (array of 3-5 concise bullet strings), "
        "key_tickers (array of ticker strings mentioned)."
    )
    user = (
        f"Article title: {title}\n"
        f"Primary tickers: {', '.join(tickers)}\n\n"
        f"Article content:\n{content[:4000]}\n\n"
        "Return JSON only."
    )

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            temperature=0.1,
            max_tokens=512,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        raw = response.choices[0].message.content or "{}"
        return json.loads(raw)
    except Exception as exc:
        logger.warning(f"[llm_utils] summarise_with_llm failed: {exc}")
        return {"rating": "Not Rated", "thesis_bullets": [], "key_tickers": tickers}
