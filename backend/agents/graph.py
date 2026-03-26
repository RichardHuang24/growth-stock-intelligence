"""
LangGraph orchestration graph for the growth stock intelligence pipeline.
"""
from __future__ import annotations

import asyncio
import datetime

from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver
from loguru import logger

from models.state import AnalysisState
from agents.nodes.orchestrate import orchestrate_node
from agents.nodes.macro_agent import macro_node
from agents.nodes.sector_agent import sector_node
from agents.nodes.fundamental_agent import fundamental_node
from agents.nodes.sa_agent import sa_node
from agents.nodes.technical_agent import technical_node
from agents.nodes.synthesis_agent import synthesis_node


# ---------------------------------------------------------------------------
# Parallel layer wrappers
# ---------------------------------------------------------------------------

def run_layer1_parallel(state: AnalysisState) -> AnalysisState:
    """
    Layer 1: Run macro and sector agents in parallel (via asyncio).
    These don't depend on each other.
    """
    logger.info("[Graph] Starting Layer 1 (macro + sector) in parallel")

    async def _run():
        loop = asyncio.get_event_loop()
        macro_future = loop.run_in_executor(None, macro_node, state)
        sector_future = loop.run_in_executor(None, sector_node, state)
        macro_result, sector_result = await asyncio.gather(macro_future, sector_future)
        return macro_result, sector_result

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        macro_result, sector_result = loop.run_until_complete(_run())
        loop.close()
    except Exception:
        # Fallback: sequential execution
        logger.warning("[Graph] Parallel execution failed, falling back to sequential")
        macro_result = macro_node(state)
        sector_result = sector_node(state)

    # Merge results
    combined_errors = (
        state.error_log
        + [e for e in macro_result.error_log if e not in state.error_log]
        + [e for e in sector_result.error_log if e not in state.error_log]
    )

    return AnalysisState(**{
        **state.model_dump(),
        "macro_output": macro_result.macro_output,
        "sector_output": sector_result.sector_output,
        "error_log": combined_errors,
    })


def run_layer2_parallel(state: AnalysisState) -> AnalysisState:
    """
    Layer 2: Run fundamental, SA, and technical agents in parallel.
    These depend on macro/sector output from Layer 1.
    """
    logger.info("[Graph] Starting Layer 2 (fundamental + SA + technical) in parallel")

    async def _run():
        loop = asyncio.get_event_loop()
        fund_future = loop.run_in_executor(None, fundamental_node, state)
        sa_future = loop.run_in_executor(None, sa_node, state)
        tech_future = loop.run_in_executor(None, technical_node, state)
        fund_result, sa_result, tech_result = await asyncio.gather(
            fund_future, sa_future, tech_future
        )
        return fund_result, sa_result, tech_result

    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        fund_result, sa_result, tech_result = loop.run_until_complete(_run())
        loop.close()
    except Exception:
        logger.warning("[Graph] Parallel execution failed, falling back to sequential")
        fund_result = fundamental_node(state)
        sa_result = sa_node(state)
        tech_result = technical_node(state)

    combined_errors = list(state.error_log)
    for result in [fund_result, sa_result, tech_result]:
        for e in result.error_log:
            if e not in combined_errors:
                combined_errors.append(e)

    return AnalysisState(**{
        **state.model_dump(),
        "fundamental_outputs": fund_result.fundamental_outputs,
        "sa_output": sa_result.sa_output,
        "technical_outputs": tech_result.technical_outputs,
        "error_log": combined_errors,
    })


def run_synthesis_node(state: AnalysisState) -> AnalysisState:
    """Wrapper for synthesis node."""
    return synthesis_node(state)


def format_report_node(state: AnalysisState) -> AnalysisState:
    """
    Build the weekly markdown report from all synthesis outputs.
    """
    logger.info("[Graph] Formatting weekly report")

    today = datetime.date.today().strftime("%Y-%m-%d")
    sections: list[str] = []

    # Header
    sections.append(f"# Growth Stock Intelligence — Weekly Report\n**{today}**\n")

    # Macro Summary
    if state.macro_output:
        m = state.macro_output
        env_emoji = {"favourable": "🟢", "neutral": "🟡", "unfavourable": "🔴"}.get(m.environment, "⚪")
        sections.append("## Macro Environment\n")
        sections.append(
            f"| Indicator | Value |\n"
            f"|-----------|-------|\n"
            f"| Environment | {env_emoji} {m.environment.upper()} |\n"
            f"| Fed Stance | {m.fed_stance.upper()} |\n"
            f"| Rate Direction | {m.rate_direction.upper()} |\n"
            f"| VIX Regime | {m.vix_regime.upper()} |\n"
            f"| Yield Curve | {m.yield_curve.upper()} |\n"
            f"| SPY Posture | {m.spy_posture.replace('_', ' ').upper()} |\n"
        )
        sections.append(f"\n{m.growth_stock_backdrop}\n")

        if m.key_risks:
            sections.append("\n**Key Risks:**\n")
            for r in m.key_risks:
                sections.append(f"- {r}\n")

        if m.key_tailwinds:
            sections.append("\n**Key Tailwinds:**\n")
            for t in m.key_tailwinds:
                sections.append(f"- {t}\n")

    # Sector Snapshot
    if state.sector_output:
        s = state.sector_output
        sections.append("\n## Sector Snapshot\n")
        sections.append(f"\n{s.sector_narrative}\n")

        if s.strongest_sectors:
            sections.append(
                f"\n**Strongest:** {', '.join(s.strongest_sectors)}  \n"
                f"**Weakest:** {', '.join(s.weakest_sectors)}  \n"
                f"**Themes:** {', '.join(s.dominant_themes)}\n"
            )

    # SA Highlights
    if state.sa_output and state.sa_output.articles_processed > 0:
        sa = state.sa_output
        sections.append("\n## Seeking Alpha Highlights\n")
        sections.append(f"\n{sa.analyst_consensus}\n")

        if sa.strong_buy_picks:
            sections.append("\n**Strong Buy Picks:**\n")
            for pick in sa.strong_buy_picks:
                sections.append(
                    f"- **{pick.get('symbol', '')}**: {pick.get('rationale', '')} "
                    f"*(by {pick.get('analyst', '')})*\n"
                )

        if sa.rating_changes:
            sections.append("\n**Rating Changes:**\n")
            for change in sa.rating_changes:
                sections.append(
                    f"- **{change.get('symbol', '')}**: "
                    f"{change.get('from_rating', '').upper()} → {change.get('to_rating', '').upper()} — "
                    f"{change.get('reason', '')}\n"
                )

    # New Candidates
    all_candidates = []
    if state.sector_output and state.sector_output.new_candidates:
        all_candidates.extend(state.sector_output.new_candidates)
    if state.sa_output and state.sa_output.new_candidates:
        for c in state.sa_output.new_candidates:
            sym = c.get("symbol", "")
            if sym and sym not in all_candidates:
                all_candidates.append(sym)

    if all_candidates:
        sections.append("\n## New Candidates\n")
        for sym in all_candidates[:8]:
            sections.append(f"- {sym}\n")

    # Individual Stock Analyses
    if state.synthesis_outputs:
        sections.append("\n## Watchlist Analysis\n")

        for symbol, synth in state.synthesis_outputs.items():
            action_badge = {
                "INITIATE": "🔵 INITIATE",
                "ADD": "🟢 ADD",
                "HOLD": "🟡 HOLD",
                "WAIT": "⚪ WAIT",
                "REDUCE": "🟠 REDUCE",
                "EXIT": "🔴 EXIT",
            }.get(synth.action, synth.action)

            sections.append(f"\n### {symbol} — {synth.company_name}\n")
            sections.append(
                f"**Action:** {action_badge}  \n"
                f"**Conviction:** {synth.conviction.upper()}  \n"
                f"**Entry Zone:** {synth.entry_zone}  \n"
                f"**Stop Loss:** {synth.stop_loss}  \n"
                f"**6-Month Target:** {synth.six_month_target}\n"
            )
            sections.append(f"\n{synth.overall_narrative}\n")

            if synth.bull_conditions:
                sections.append("\n**Bull Conditions:**\n")
                for cond in synth.bull_conditions:
                    sections.append(f"- {cond}\n")

            if synth.bear_conditions:
                sections.append("\n**Bear Conditions:**\n")
                for cond in synth.bear_conditions:
                    sections.append(f"- {cond}\n")

            if synth.key_dates:
                sections.append("\n**Key Dates:**\n")
                for date in synth.key_dates:
                    sections.append(f"- {date}\n")

            sections.append("\n---\n")

    # Errors (if any)
    if state.error_log:
        sections.append("\n## Processing Notes\n")
        for err in state.error_log:
            sections.append(f"- ⚠️ {err}\n")

    report_markdown = "".join(sections)
    logger.info(f"[Graph] Report formatted — {len(report_markdown)} chars")

    return AnalysisState(**{
        **state.model_dump(),
        "weekly_report_markdown": report_markdown,
    })


def error_handler_node(state: AnalysisState) -> AnalysisState:
    """
    Handle pipeline errors — log and return state as-is.
    """
    logger.error(f"[Graph] Pipeline error handler triggered. Errors: {state.error_log}")
    return state


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def build_graph():
    """
    Build and compile the LangGraph StateGraph.
    Returns a compiled graph ready to invoke.
    """
    builder = StateGraph(AnalysisState)

    builder.add_node("orchestrate",     orchestrate_node)
    builder.add_node("layer1_parallel", run_layer1_parallel)
    builder.add_node("layer2_parallel", run_layer2_parallel)
    builder.add_node("synthesis",       run_synthesis_node)
    builder.add_node("format_report",   format_report_node)
    builder.add_node("error_handler",   error_handler_node)

    builder.add_edge(START,             "orchestrate")
    builder.add_edge("layer1_parallel", "layer2_parallel")
    builder.add_edge("layer2_parallel", "synthesis")
    builder.add_edge("synthesis",       "format_report")
    builder.add_edge("format_report",   END)
    builder.add_edge("error_handler",   END)

    builder.add_conditional_edges(
        "orchestrate",
        lambda s: "error_handler" if s.error_log else "layer1_parallel",
        {"layer1_parallel": "layer1_parallel", "error_handler": "error_handler"},
    )

    memory = MemorySaver()
    return builder.compile(checkpointer=memory)
