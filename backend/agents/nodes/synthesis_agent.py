"""
Synthesis Agent — integrate all signals into a final investment recommendation.
Writes in paragraphs, not bullets. temperature=0.4.
"""
from __future__ import annotations

import json
import os

from tools.llm_utils import call_claude_json
from loguru import logger

from core.observability import traceable

from models.state import AnalysisState, SynthesisOutput


SYNTHESIS_JSON_SCHEMA = {
    "name": "SynthesisOutput",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "symbol": {"type": "string"},
            "company_name": {"type": "string"},
            "action": {
                "type": "string",
                "enum": ["INITIATE", "ADD", "HOLD", "WAIT", "REDUCE", "EXIT"],
                "description": "Trading action recommendation",
            },
            "conviction": {
                "type": "string",
                "enum": ["high", "medium", "low"],
            },
            "entry_zone": {
                "type": "string",
                "description": "Entry price range as string e.g. '$140-$148'",
            },
            "stop_loss": {
                "type": "string",
                "description": "Stop loss level as string e.g. '$128'",
            },
            "six_month_target": {
                "type": "string",
                "description": "Six-month price target as string e.g. '$200'",
            },
            "thesis_summary": {
                "type": "string",
                "description": "2-3 sentence paragraph summarising the investment thesis",
            },
            "environment_assessment": {
                "type": "string",
                "description": "Paragraph assessing how the macro/sector environment affects this position",
            },
            "fundamental_read": {
                "type": "string",
                "description": "Paragraph describing the fundamental quality and trajectory",
            },
            "technical_read": {
                "type": "string",
                "description": "Paragraph describing the technical setup and price action",
            },
            "action_rationale": {
                "type": "string",
                "description": "Paragraph explaining why this specific action is recommended now",
            },
            "bull_conditions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "3-5 conditions that would validate the bull case",
            },
            "bear_conditions": {
                "type": "array",
                "items": {"type": "string"},
                "description": "3-5 conditions that would invalidate the thesis",
            },
            "key_dates": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Important upcoming dates (earnings, conferences, catalysts)",
            },
            "overall_narrative": {
                "type": "string",
                "description": "All paragraphs joined into one cohesive investment narrative",
            },
        },
        "required": [
            "symbol", "company_name", "action", "conviction", "entry_zone",
            "stop_loss", "six_month_target", "thesis_summary", "environment_assessment",
            "fundamental_read", "technical_read", "action_rationale",
            "bull_conditions", "bear_conditions", "key_dates", "overall_narrative",
        ],
        "additionalProperties": False,
    },
}


def _synthesise_single_stock(symbol: str, state: AnalysisState) -> SynthesisOutput:
    """Run synthesis for a single stock, integrating all agent outputs."""
    logger.info(f"[SynthesisAgent] Synthesising {symbol}")

    macro = state.macro_output
    sector = state.sector_output
    fundamental = state.fundamental_outputs.get(symbol)
    sa = state.sa_output
    technical = state.technical_outputs.get(symbol)

    # Build comprehensive context
    macro_ctx = {}
    if macro:
        macro_ctx = {
            "environment": macro.environment,
            "fed_stance": macro.fed_stance,
            "rate_direction": macro.rate_direction,
            "vix_regime": macro.vix_regime,
            "yield_curve": macro.yield_curve,
            "spy_posture": macro.spy_posture,
            "growth_stock_backdrop": macro.growth_stock_backdrop,
            "key_risks": macro.key_risks,
            "key_tailwinds": macro.key_tailwinds,
        }

    sector_ctx = {}
    if sector:
        sector_ctx = {
            "strongest_sectors": sector.strongest_sectors,
            "weakest_sectors": sector.weakest_sectors,
            "dominant_themes": sector.dominant_themes,
            "sector_position": sector.watchlist_sector_position.get(symbol, "neutral"),
            "key_catalysts": sector.key_catalysts,
        }

    fund_ctx = {}
    if fundamental:
        fund_ctx = {
            "revenue_growth_yoy": fundamental.revenue_growth_yoy,
            "revenue_trend": fundamental.revenue_trend,
            "gross_margin_trend": fundamental.gross_margin_trend,
            "eps_beat_rate_8q": fundamental.eps_beat_rate_8q,
            "guidance_tone": fundamental.guidance_tone,
            "moat_description": fundamental.moat_description,
            "management_signal": fundamental.management_signal,
            "valuation_comment": fundamental.valuation_comment,
            "next_earnings_date": fundamental.next_earnings_date,
            "next_catalyst": fundamental.next_catalyst,
            "thesis_intact": fundamental.thesis_intact,
            "thesis_change_reason": fundamental.thesis_change_reason,
            "fundamental_narrative": fundamental.fundamental_narrative,
            "key_risks": fundamental.key_risks,
        }
        company_name = fundamental.symbol  # will be overridden by LLM

    sa_ctx = {}
    if sa:
        sa_ctx = {
            "sa_rating": sa.watchlist_ratings.get(symbol, "hold"),
            "thesis_updates": sa.watchlist_thesis_updates.get(symbol, []),
            "analyst_consensus": sa.analyst_consensus,
        }

    tech_ctx = {}
    if technical:
        tech_ctx = {
            "primary_trend": technical.primary_trend,
            "monthly_trend": technical.monthly_trend,
            "weekly_trend": technical.weekly_trend,
            "daily_trend": technical.daily_trend,
            "price_vs_52w_pct": technical.price_vs_52w_pct,
            "ema_alignment": technical.ema_alignment,
            "rsi": technical.rsi,
            "rsi_context": technical.rsi_context,
            "macd_context": technical.macd_context,
            "volume_context": technical.volume_context,
            "pattern_detected": technical.pattern_detected,
            "pattern_description": technical.pattern_description,
            "entry_zone_low": technical.entry_zone_low,
            "entry_zone_high": technical.entry_zone_high,
            "stop_loss_level": technical.stop_loss_level,
            "stop_loss_rationale": technical.stop_loss_rationale,
            "chart_narrative": technical.chart_narrative,
            "key_support_levels": technical.key_support_levels,
            "key_resistance_levels": technical.key_resistance_levels,
        }

    context = {
        "symbol": symbol,
        "macro_context": macro_ctx,
        "sector_context": sector_ctx,
        "fundamental_context": fund_ctx,
        "seeking_alpha_context": sa_ctx,
        "technical_context": tech_ctx,
    }

    import datetime as _dt
    system_prompt = (
        "You are a senior portfolio manager with 20 years of experience in growth equity investing. "
        "You have deep expertise in semiconductors, technology, and disruptive growth companies. "
        "You integrate macro context, sector rotation, fundamental analysis, and technical setups "
        "into precise, actionable investment decisions.\n\n"
        "Your writing style is direct, professional, and paragraph-based — never use bullet points in narrative fields. "
        "Write as if briefing a portfolio management team at the Monday morning investment committee.\n\n"
        "Rules: Never say 'based on my analysis' or 'as an AI'. Write in declarative sentences. "
        "Be specific about price levels, percentages, and timeframes. "
        "The 'overall_narrative' field must join thesis_summary + environment_assessment + "
        "fundamental_read + technical_read + action_rationale into one flowing narrative. "
        f"For 'action': INITIATE/ADD/HOLD/WAIT/REDUCE/EXIT. Today's date: {_dt.date.today()}.\n\n"
        "You MUST respond with a single valid JSON object only — no markdown, no explanation, no code fences. "
        "Keys required: symbol (string), company_name (string), action (INITIATE|ADD|HOLD|WAIT|REDUCE|EXIT), "
        "conviction (high|medium|low), entry_zone (string like '$870-890'), stop_loss (string), "
        "six_month_target (string), thesis_summary (paragraph), environment_assessment (paragraph), "
        "fundamental_read (paragraph), technical_read (paragraph), action_rationale (one sentence), "
        "bull_conditions (array of strings), bear_conditions (array of strings), "
        "key_dates (array of strings), overall_narrative (full joined narrative string)."
    )

    user_prompt = (
        f"Synthesise all available intelligence for {symbol}:\n\n"
        f"{json.dumps(context, indent=2)}\n\n"
        "Produce a complete SynthesisOutput. Write all narrative fields as flowing paragraphs. "
        "Be precise on entry zone, stop loss, and six-month target. Return JSON only."
    )

    data = call_claude_json(system_prompt, user_prompt, temperature=0.4, max_tokens=8192)
    data["symbol"] = symbol

    # Build overall_narrative by joining paragraphs if LLM didn't do it
    if not data.get("overall_narrative") or len(data["overall_narrative"]) < 100:
        parts = [
            data.get("thesis_summary", ""),
            data.get("environment_assessment", ""),
            data.get("fundamental_read", ""),
            data.get("technical_read", ""),
            data.get("action_rationale", ""),
        ]
        data["overall_narrative"] = " ".join(p for p in parts if p)

    return SynthesisOutput(**data)


@traceable("SynthesisAgent", tags=["synthesis"])
def synthesis_node(state: AnalysisState) -> AnalysisState:
    """
    Run synthesis for all watchlist stocks.
    """
    logger.info(f"[SynthesisAgent] Starting synthesis for {state.watchlist}")

    synthesis_outputs = dict(state.synthesis_outputs)

    for symbol in state.watchlist:
        try:
            output = _synthesise_single_stock(symbol, state)
            synthesis_outputs[symbol] = output
            logger.info(
                f"[SynthesisAgent] {symbol} complete — action={output.action}, "
                f"conviction={output.conviction}"
            )
        except Exception as exc:
            msg = f"[SynthesisAgent] Error for {symbol}: {exc}"
            logger.error(msg)
            fallback = SynthesisOutput(
                symbol=symbol,
                company_name=symbol,
                action="HOLD",
                conviction="low",
                entry_zone="N/A",
                stop_loss="N/A",
                six_month_target="N/A",
                thesis_summary="Synthesis unavailable due to error.",
                environment_assessment="",
                fundamental_read="",
                technical_read="",
                action_rationale="",
                bull_conditions=[],
                bear_conditions=[],
                key_dates=[],
                overall_narrative="Synthesis data unavailable due to processing error.",
            )
            synthesis_outputs[symbol] = fallback
            state = AnalysisState(**{
                **state.model_dump(),
                "error_log": state.error_log + [msg],
            })

    return AnalysisState(**{
        **state.model_dump(),
        "synthesis_outputs": synthesis_outputs,
    })
