"""
Task 5c — RAG Context Builder
==============================
Formats retrieved chunks into a clean context block for the Chatbot Agent's
system prompt, with a Sources section listing which reports were used.
"""
from __future__ import annotations

from rag.models import RetrievedChunk


_AGENT_LABELS = {
    "macro":       "Macro Environment",
    "sector":      "Sector Rotation",
    "fundamental": "Fundamental Analysis",
    "technical":   "Technical Analysis",
    "synthesis":   "Investment Recommendation",
    "sa":          "Seeking Alpha Intelligence",
}

_SIGNAL_ICONS = {
    "buy":        "🟢 BUY",
    "strong_buy": "🟢 STRONG BUY",
    "hold":       "🟡 HOLD",
    "wait":       "🟡 WAIT",
    "sell":       "🔴 SELL",
    "watch":      "👁  WATCH",
}


def build_context(chunks: list[RetrievedChunk], max_chars: int = 6000) -> str:
    """
    Format retrieved chunks into a context block for an LLM system prompt.

    Structure:
        ## Context from Analysis Reports
        ### [Label] — [Ticker] — [Date]  (Signal: BUY | relevance: 0.91)
        <content>
        ...
        ## Sources
        - [doc_id]: [label] for [ticker] on [date]
    """
    if not chunks:
        return ""

    sections: list[str] = ["## Context from Analysis Reports\n"]
    char_count = 0

    for chunk in chunks:
        label  = _AGENT_LABELS.get(chunk.agent, chunk.agent.title())
        signal = _SIGNAL_ICONS.get(chunk.signal, chunk.signal.upper())
        header = (
            f"### {label} — {chunk.ticker} — {chunk.date}  "
            f"(Signal: {signal} | relevance: {chunk.score:.2f})\n"
        )
        body   = chunk.content.strip() + "\n\n"

        if char_count + len(header) + len(body) > max_chars:
            break

        sections.append(header + body)
        char_count += len(header) + len(body)

    # Sources section
    sources: list[str] = ["\n## Sources\n"]
    for chunk in chunks:
        label = _AGENT_LABELS.get(chunk.agent, chunk.agent.title())
        sources.append(f"- **{chunk.doc_id}**: {label} for {chunk.ticker} on {chunk.date}\n")

    return "".join(sections) + "".join(sources)


def extract_source_list(chunks: list[RetrievedChunk]) -> list[str]:
    """
    Return a plain list of source strings for the /api/chat response payload.
    Format: "Macro Environment — MARKET — 2026-04-02"
    """
    seen: set[str] = set()
    sources: list[str] = []
    for chunk in chunks:
        label = _AGENT_LABELS.get(chunk.agent, chunk.agent.title())
        entry = f"{label} — {chunk.ticker} — {chunk.date}"
        if entry not in seen:
            seen.add(entry)
            sources.append(entry)
    return sources
