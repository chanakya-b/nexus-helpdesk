"""Retrieval with similarity threshold. Score = cosine similarity (1 - distance)."""
from __future__ import annotations

from app.config import get_settings
from app.rag.embeddings import embed_query
from app.rag.vectorstore import get_collection


def retrieve(question: str, category: str | None = None, top_k: int | None = None,
             min_score: float | None = None) -> list[dict]:
    s = get_settings()
    top_k = top_k or s.retrieval_top_k
    min_score = s.retrieval_min_score if min_score is None else min_score
    col = get_collection()
    if col.count() == 0:
        return []
    where = {"category": category} if category in ("HR", "IT") else None
    res = col.query(query_embeddings=[embed_query(question)], n_results=top_k, where=where,
                    include=["documents", "metadatas", "distances"])
    out = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        score = 1.0 - float(dist)
        if score >= min_score:
            out.append({"text": doc, "score": round(score, 4), **{k: meta[k] for k in (
                "document", "policy_id", "category", "page_start", "page_end", "section")}})
    return out
