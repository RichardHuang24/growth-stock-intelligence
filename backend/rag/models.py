"""
Task 5 — RAG Pydantic models.
"""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class RAGDocument(BaseModel):
    """A single chunk to be embedded and stored in ChromaDB."""
    doc_id: str                     # unique ID: "{ticker}_{date}_{agent}"
    content: str                    # the text to embed + retrieve
    ticker: str
    date: str                       # ISO date string: "2026-04-02"
    agent: str                      # "macro" | "sector" | "fundamental" | "sa" | "technical" | "synthesis"
    signal: str = "hold"            # "buy" | "hold" | "sell" | "watch"
    confidence: str = "medium"      # "high" | "medium" | "low"
    collection: str = "stock_analysis_reports"


class RetrievedChunk(BaseModel):
    """A chunk returned from ChromaDB semantic search."""
    doc_id: str
    content: str
    ticker: str
    date: str
    agent: str
    signal: str
    confidence: str
    score: float = Field(default=0.0, description="Cosine similarity score (0–1)")
