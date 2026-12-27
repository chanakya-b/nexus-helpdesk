"""ChromaDB persistent store (cosine space)."""
from __future__ import annotations

import chromadb

from app.config import get_settings

COLLECTION = "policies"
_client = None


def get_collection():
    global _client
    if _client is None:
        path = get_settings().path(get_settings().chroma_path)
        path.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(path))
    return _client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def reset_client() -> None:
    global _client
    _client = None
