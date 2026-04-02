"""
Task 5b — RAG Retriever
========================
Semantic search over ChromaDB stock_analysis_reports collection.
"""
from __future__ import annotations

import os
from typing import Optional

from loguru import logger

from rag.models import RetrievedChunk


def _get_chroma_client():
    try:
        import chromadb
        host = os.getenv("CHROMADB_HOST", "localhost")
        port = int(os.getenv("CHROMADB_PORT", "8002"))
        client = chromadb.HttpClient(host=host, port=port)
        client.heartbeat()
        return client
    except Exception as exc:
        logger.warning(f"[RAG] ChromaDB HTTP unavailable ({exc}) — using EphemeralClient")
        import chromadb
        return chromadb.EphemeralClient()


def _embed_query(query: str) -> list[float]:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    resp = client.embeddings.create(model="text-embedding-3-small", input=[query])
    return resp.data[0].embedding


async def retrieve_relevant_context(
    query: str,
    ticker: Optional[str] = None,
    top_k: int = 5,
    date_from: Optional[str] = None,
) -> list[RetrievedChunk]:
    """
    Semantic search over stored analysis reports.

    Args:
        query:     Natural-language question or topic
        ticker:    If set, filter results to this ticker (plus MARKET/SECTOR/SA)
        top_k:     Number of chunks to return
        date_from: ISO date string — only return docs on or after this date

    Returns:
        List of RetrievedChunk, sorted by relevance (highest score first)
    """
    try:
        query_embedding = _embed_query(query)

        client     = _get_chroma_client()
        collection = client.get_or_create_collection(
            name="stock_analysis_reports",
            metadata={"hnsw:space": "cosine"},
        )

        # Build where filter
        where: dict = {}
        if ticker and date_from:
            where = {
                "$and": [
                    {"$or": [{"ticker": {"$eq": ticker}}, {"ticker": {"$in": ["MARKET", "SECTOR", "SA"]}}]},
                    {"date": {"$gte": date_from}},
                ]
            }
        elif ticker:
            where = {"$or": [{"ticker": {"$eq": ticker}}, {"ticker": {"$in": ["MARKET", "SECTOR", "SA"]}}]}
        elif date_from:
            where = {"date": {"$gte": date_from}}

        query_kwargs: dict = {
            "query_embeddings": [query_embedding],
            "n_results": min(top_k, max(1, collection.count())),
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            query_kwargs["where"] = where

        results = collection.query(**query_kwargs)

        chunks: list[RetrievedChunk] = []
        docs      = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        ids       = results.get("ids", [[]])[0]

        for doc_id, content, meta, dist in zip(ids, docs, metadatas, distances):
            # ChromaDB cosine distance: 0 = identical, 2 = opposite → convert to similarity
            score = round(1.0 - (dist / 2.0), 4)
            chunks.append(RetrievedChunk(
                doc_id=doc_id,
                content=content,
                ticker=meta.get("ticker", ""),
                date=meta.get("date", ""),
                agent=meta.get("agent", ""),
                signal=meta.get("signal", "hold"),
                confidence=meta.get("confidence", "medium"),
                score=score,
            ))

        logger.debug(f"[RAG] Retrieved {len(chunks)} chunks for query: '{query[:60]}'")
        return chunks

    except Exception as exc:
        logger.warning(f"[RAG] Retrieval failed: {exc}")
        return []


def retrieve_relevant_context_sync(
    query: str,
    ticker: Optional[str] = None,
    top_k: int = 5,
    date_from: Optional[str] = None,
) -> list[RetrievedChunk]:
    """Synchronous wrapper for use in non-async contexts."""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(
                    asyncio.run,
                    retrieve_relevant_context(query, ticker, top_k, date_from),
                )
                return future.result(timeout=15)
        else:
            return loop.run_until_complete(
                retrieve_relevant_context(query, ticker, top_k, date_from)
            )
    except Exception as exc:
        logger.warning(f"[RAG] Sync retrieval failed: {exc}")
        return []
