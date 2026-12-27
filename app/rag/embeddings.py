"""Embedding model wrapper (bge-small-en-v1.5, normalized, cosine)."""
from __future__ import annotations

import threading

from app.config import get_settings

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
_lock = threading.Lock()
_model = None
_tok = None


def _load():
    global _model, _tok
    with _lock:
        if _model is None:
            from sentence_transformers import SentenceTransformer

            _model = SentenceTransformer(get_settings().embedding_model, device="cpu")
            _tok = _model.tokenizer
    return _model


def token_count(text: str) -> int:
    _load()
    return len(_tok.encode(text, add_special_tokens=False))


def embed_documents(texts: list[str]) -> list[list[float]]:
    return _load().encode(texts, normalize_embeddings=True, batch_size=16).tolist()


def embed_query(question: str) -> list[float]:
    return _load().encode([QUERY_PREFIX + question], normalize_embeddings=True).tolist()[0]


def unload() -> None:
    global _model, _tok
    with _lock:
        _model = _tok = None
