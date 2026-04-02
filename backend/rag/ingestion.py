"""
Task 5a — RAG Ingestion
========================
After every completed analysis run, chunk each agent's output into a
RAGDocument, embed it with text-embedding-3-small, and upsert into ChromaDB.

Collection: "stock_analysis_reports"
One document per (ticker, date, agent) — upserted so re-runs overwrite.
"""
from __future__ import annotations

import datetime
import os
from typing import Optional

from loguru import logger

from models.state import AnalysisState
from rag.models import RAGDocument


# ---------------------------------------------------------------------------
# ChromaDB client factory
# ---------------------------------------------------------------------------

def _get_chroma_client():
    """Return a ChromaDB HttpClient. Falls back to in-process EphemeralClient if unavailable."""
    try:
        import chromadb
        host = os.getenv("CHROMADB_HOST", "localhost")
        port = int(os.getenv("CHROMADB_PORT", "8002"))
        client = chromadb.HttpClient(host=host, port=port)
        client.heartbeat()          # raises if server unreachable
        return client
    except Exception as exc:
        logger.warning(f"[RAG] ChromaDB HTTP unavailable ({exc}) — using in-process EphemeralClient")
        import chromadb
        return chromadb.EphemeralClient()


def _get_collection(client):
    return client.get_or_create_collection(
        name="stock_analysis_reports",
        metadata={"hnsw:space": "cosine"},
    )


# ---------------------------------------------------------------------------
# Embedding helper
# ---------------------------------------------------------------------------

def _embed(texts: list[str]) -> list[list[float]]:
    """Embed a list of strings with text-embedding-3-small via OpenAI."""
    from openai import OpenAI
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("[RAG] OPENAI_API_KEY not set — cannot embed documents")
    client = OpenAI(api_key=api_key)
    resp = client.embeddings.create(model="text-embedding-3-small", input=texts)
    return [item.embedding for item in resp.data]


# ---------------------------------------------------------------------------
# Document builder — one per agent section
# ---------------------------------------------------------------------------

def _build_documents(state: AnalysisState) -> list[RAGDocument]:
    """Convert a completed AnalysisState into a flat list of RAGDocuments."""
    today = datetime.date.today().isoformat()
    docs: list[RAGDocument] = []

    # ── Macro ────────────────────────────────────────────────────────────────
    if state.macro_output:
        m = state.macro_output
        text = (
            f"MACRO ENVIRONMENT — {today}\n"
            f"Environment: {m.environment}\n"
            f"Fed stance: {m.fed_stance} / {m.rate_direction}\n"
            f"VIX regime: {m.vix_regime}\n"
            f"Yield curve: {m.yield_curve}\n"
            f"SPY posture: {m.spy_posture}\n"
            f"SPY: ${m.spy_price} ({m.spy_1d_pct}% today)\n"
            f"QQQ: ${m.qqq_price} ({m.qqq_1d_pct}% today)\n"
            f"Growth backdrop: {m.growth_stock_backdrop}\n"
            f"Key risks: {'; '.join(m.key_risks)}\n"
            f"Key tailwinds: {'; '.join(m.key_tailwinds)}"
        )
        docs.append(RAGDocument(
            doc_id=f"macro_{today}",
            content=text,
            ticker="MARKET",
            date=today,
            agent="macro",
            signal="hold" if m.environment == "neutral" else (
                "sell" if m.environment == "unfavourable" else "buy"
            ),
            confidence="high",
        ))

    # ── Sector ───────────────────────────────────────────────────────────────
    if state.sector_output:
        s = state.sector_output
        text = (
            f"SECTOR ROTATION — {today}\n"
            f"Strongest sectors: {', '.join(s.strongest_sectors)}\n"
            f"Weakest sectors: {', '.join(s.weakest_sectors)}\n"
            f"Dominant themes: {', '.join(s.dominant_themes)}\n"
            f"Key catalysts: {'; '.join(s.key_catalysts)}\n"
            f"Demand drivers: {'; '.join(s.demand_drivers)}\n"
            f"New candidates: {', '.join(s.new_candidates)}\n"
            f"Narrative: {s.sector_narrative}"
        )
        docs.append(RAGDocument(
            doc_id=f"sector_{today}",
            content=text,
            ticker="SECTOR",
            date=today,
            agent="sector",
            signal="hold",
            confidence="medium",
        ))

    # ── Seeking Alpha ─────────────────────────────────────────────────────────
    if state.sa_output:
        sa = state.sa_output
        text = (
            f"SEEKING ALPHA INTELLIGENCE — {today}\n"
            f"Articles processed: {sa.articles_processed}\n"
            f"Analyst consensus: {sa.analyst_consensus}\n"
            f"Watchlist ratings: {sa.watchlist_ratings}\n"
            f"Strong buy picks: {sa.strong_buy_picks}\n"
            f"New candidates: {sa.new_candidates}\n"
            f"Rating changes: {sa.rating_changes}"
        )
        docs.append(RAGDocument(
            doc_id=f"sa_{today}",
            content=text,
            ticker="SA",
            date=today,
            agent="sa",
            signal="hold",
            confidence="medium",
        ))

    # ── Per-stock: Fundamental, Technical, Synthesis ─────────────────────────
    watchlist = state.watchlist or list(state.synthesis_outputs.keys())

    for ticker in watchlist:
        fund = state.fundamental_outputs.get(ticker)
        tech = state.technical_outputs.get(ticker)
        synth = state.synthesis_outputs.get(ticker)

        if fund:
            text = (
                f"FUNDAMENTAL ANALYSIS — {ticker} — {today}\n"
                f"Revenue growth YoY: {fund.revenue_growth_yoy}%\n"
                f"Revenue trend: {fund.revenue_trend}\n"
                f"Gross margin trend: {fund.gross_margin_trend}\n"
                f"EPS beat rate (8Q): {fund.eps_beat_rate_8q}\n"
                f"Guidance tone: {fund.guidance_tone}\n"
                f"Moat: {fund.moat_description}\n"
                f"Management signal: {fund.management_signal}\n"
                f"Valuation: {fund.valuation_comment}\n"
                f"Next earnings: {fund.next_earnings_date}\n"
                f"Thesis intact: {fund.thesis_intact}\n"
                f"Narrative: {fund.fundamental_narrative}\n"
                f"Key risks: {'; '.join(fund.key_risks)}"
            )
            docs.append(RAGDocument(
                doc_id=f"fundamental_{ticker}_{today}",
                content=text,
                ticker=ticker,
                date=today,
                agent="fundamental",
                signal="buy" if fund.thesis_intact else "hold",
                confidence="high" if fund.eps_beat_rate_8q > 0.7 else "medium",
            ))

        if tech:
            text = (
                f"TECHNICAL ANALYSIS — {ticker} — {today}\n"
                f"Primary trend: {tech.primary_trend}\n"
                f"Weekly trend: {tech.weekly_trend} | Daily: {tech.daily_trend}\n"
                f"RSI: {tech.rsi} ({tech.rsi_context})\n"
                f"MACD: {tech.macd_context}\n"
                f"Volume: {tech.volume_context}\n"
                f"EMA alignment: {tech.ema_alignment}\n"
                f"Price vs 52w high: {tech.price_vs_52w_pct}%\n"
                f"Pattern: {tech.pattern_detected} — {tech.pattern_description}\n"
                f"Entry zone: ${tech.entry_zone_low}–${tech.entry_zone_high}\n"
                f"Stop loss: ${tech.stop_loss_level} ({tech.stop_loss_rationale})\n"
                f"Key support: {tech.key_support_levels}\n"
                f"Key resistance: {tech.key_resistance_levels}\n"
                f"Chart narrative: {tech.chart_narrative}"
            )
            signal = "buy" if tech.rsi < 40 and tech.primary_trend == "uptrend" else (
                "sell" if tech.rsi > 65 else "hold"
            )
            docs.append(RAGDocument(
                doc_id=f"technical_{ticker}_{today}",
                content=text,
                ticker=ticker,
                date=today,
                agent="technical",
                signal=signal,
                confidence="high",
            ))

        if synth:
            text = (
                f"SYNTHESIS / RECOMMENDATION — {ticker} — {today}\n"
                f"Company: {synth.company_name}\n"
                f"Action: {synth.action} | Conviction: {synth.conviction}\n"
                f"Entry zone: {synth.entry_zone}\n"
                f"Stop loss: {synth.stop_loss}\n"
                f"6-month target: {synth.six_month_target}\n"
                f"Thesis: {synth.thesis_summary}\n"
                f"Environment assessment: {synth.environment_assessment}\n"
                f"Fundamental read: {synth.fundamental_read}\n"
                f"Technical read: {synth.technical_read}\n"
                f"Action rationale: {synth.action_rationale}\n"
                f"Bull conditions: {'; '.join(synth.bull_conditions)}\n"
                f"Bear conditions: {'; '.join(synth.bear_conditions)}\n"
                f"Key dates: {'; '.join(synth.key_dates)}\n"
                f"Overall narrative: {synth.overall_narrative}"
            )
            docs.append(RAGDocument(
                doc_id=f"synthesis_{ticker}_{today}",
                content=text,
                ticker=ticker,
                date=today,
                agent="synthesis",
                signal=synth.action.lower().replace(" ", "_"),
                confidence=synth.conviction,
            ))

    return docs


# ---------------------------------------------------------------------------
# Main ingest function
# ---------------------------------------------------------------------------

def ingest_analysis_report(state: AnalysisState) -> int:
    """
    Chunk a completed AnalysisState, embed each chunk, and upsert into ChromaDB.
    Returns the number of documents ingested.
    Called automatically after each full analysis run.
    """
    try:
        docs = _build_documents(state)
        if not docs:
            logger.warning("[RAG] No documents to ingest — state may be empty")
            return 0

        texts = [d.content for d in docs]
        ids   = [d.doc_id  for d in docs]
        metadatas = [
            {
                "ticker":     d.ticker,
                "date":       d.date,
                "agent":      d.agent,
                "signal":     d.signal,
                "confidence": d.confidence,
            }
            for d in docs
        ]

        logger.info(f"[RAG] Embedding {len(texts)} documents...")
        embeddings = _embed(texts)

        client     = _get_chroma_client()
        collection = _get_collection(client)

        collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        logger.info(f"[RAG] Ingested {len(docs)} documents into ChromaDB — collection: stock_analysis_reports")
        return len(docs)

    except Exception as exc:
        # Non-fatal — log and continue (RAG failure must not break analysis pipeline)
        logger.error(f"[RAG] Ingestion failed (non-fatal): {exc}")
        return 0
