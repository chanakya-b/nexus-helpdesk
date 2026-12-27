"""Policy ingestion. A separate script, never run at app startup.

Unchanged files (same SHA-256) are skipped, changed files are replaced, deleted files are removed.
Chunk IDs: {doc_stem}:{section_index}:{chunk_index}.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

from app.config import get_settings
from app.rag.chunking import chunk_document, file_hash
from app.rag.embeddings import embed_documents
from app.rag.vectorstore import get_collection

_ID_RE = re.compile(r"^(HR|IT)-POL-\d{3}")


def _policy_meta(path: Path) -> tuple[str, str]:
    """Policy ID and category from the PDF metadata title ('HR-POL-001 Leave Policy')."""
    import pymupdf as fitz

    with fitz.open(path) as d:
        title = d.metadata.get("title") or ""
    m = _ID_RE.match(title)
    if m:
        return title.split()[0], m.group(1)
    cat = "HR" if path.name.split("_")[1] == "HR" else "IT"
    return "UNKNOWN", cat


def ingest(rebuild: bool = False) -> dict:
    s = get_settings()
    pdfs = sorted(s.path(s.policy_dir).glob("*.pdf"))
    col = get_collection()
    if rebuild:
        existing = col.get(include=[])["ids"]
        if existing:
            col.delete(ids=existing)
    summary = {"added": [], "updated": [], "skipped": [], "removed": [], "chunks": 0}
    on_disk = {p.name for p in pdfs}
    known = {m["document"] for m in col.get(include=["metadatas"])["metadatas"]}
    for gone in sorted(known - on_disk):
        col.delete(where={"document": gone})
        summary["removed"].append(gone)
    for p in pdfs:
        h = file_hash(p)
        old = col.get(where={"document": p.name}, include=["metadatas"], limit=1)["metadatas"]
        if old and old[0].get("file_hash") == h:
            summary["skipped"].append(p.name)
            continue
        if old:
            col.delete(where={"document": p.name})
        policy_id, category = _policy_meta(p)
        chunks = chunk_document(p)
        texts = [f"{p.stem.replace('_', ' ')} - {c.section}\n{c.text}" for c in chunks]
        col.add(
            ids=[f"{p.stem}:{c.section_index}:{c.chunk_index}" for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=embed_documents(texts),
            metadatas=[{
                "document": p.name, "policy_id": policy_id, "category": category,
                "page_start": c.page_start, "page_end": c.page_end, "section": c.section,
                "content_hash": hashlib.sha256(c.text.encode()).hexdigest()[:16], "file_hash": h,
            } for c in chunks],
        )
        summary["updated" if old else "added"].append(p.name)
        summary["chunks"] += len(chunks)
    return summary
