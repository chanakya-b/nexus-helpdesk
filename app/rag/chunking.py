"""PDF text extraction, section detection and token-aware chunking.

bge-small-en-v1.5 truncates input at 512 tokens, so chunks are ~450 tokens with 80 tokens of overlap
(measured with the embedding model's own tokenizer), leaving headroom for the context prefix.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf as fitz  # PyMuPDF

from app.rag.embeddings import token_count

CHUNK_TOKENS = 450
OVERLAP_TOKENS = 80
HEADER_PREFIX = "Northstar Technologies (Fictional Demo Company)"
NOTICE_PREFIX = "This is a fictional document"
QUICK_REF = "Quick reference - common questions"
_HEAD_RE = re.compile(r"^(\d+)\.\s+(.{2,80})$")
_PAGE_RE = re.compile(r"^Page \d+$")


@dataclass
class Unit:
    text: str
    page: int


@dataclass
class Chunk:
    section_index: int
    chunk_index: int
    section: str
    text: str
    page_start: int
    page_end: int


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_blocks(path: Path) -> tuple[list[tuple[int, str]], dict]:
    """Return [(page_no, block_text)] with headers/footers stripped, plus document metadata."""
    out: list[tuple[int, str]] = []
    with fitz.open(path) as doc:
        for pno, page in enumerate(doc, start=1):
            for b in page.get_text("blocks"):
                if b[6] != 0:
                    continue
                text = " ".join(b[4].split())
                if not text or text.startswith(HEADER_PREFIX) or _PAGE_RE.match(text) or text.startswith(NOTICE_PREFIX):
                    continue
                out.append((pno, text))
    return out, {}


def is_heading(text: str, expected: int) -> str | None:
    """A heading is 'N. Title' where N is the next expected section number. Numbered steps are full
    sentences ending in a period, so they are never mistaken for headings."""
    m = _HEAD_RE.match(text)
    if not m or int(m.group(1)) != expected:
        return None
    title = m.group(2).strip()
    if title.endswith((".", ":", "?")) or len(title.split()) > 9:
        return None
    return title


def split_sections(blocks: list[tuple[int, str]]) -> list[tuple[str, list[Unit]]]:
    sections: list[tuple[str, list[Unit]]] = [("Document information", [])]
    expected = 1
    for page, text in blocks:
        h = is_heading(text, expected)
        if h:
            sections.append((f"{expected}. {h}", []))
            expected += 1
        elif text == QUICK_REF:
            sections.append((QUICK_REF, []))
        else:
            sections[-1][1].append(Unit(text, page))
    return [s for s in sections if s[1]]


_SENT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def _sentences(units: list[Unit]) -> list[Unit]:
    out: list[Unit] = []
    for u in units:
        for s in _SENT_RE.split(u.text):
            if s.strip():
                out.append(Unit(s.strip(), u.page))
    return out


def chunk_section(units: list[Unit], max_tokens: int = CHUNK_TOKENS, overlap: int = OVERLAP_TOKENS):
    """Recursive packing: paragraphs stay whole when they fit; long ones fall back to sentences."""
    total = sum(token_count(u.text) for u in units)
    if total <= max_tokens:
        return [units]
    sents = _sentences(units)
    chunks: list[list[Unit]] = []
    cur: list[Unit] = []
    cur_tok = 0
    for s in sents:
        t = token_count(s.text)
        if cur and cur_tok + t > max_tokens:
            chunks.append(cur)
            keep: list[Unit] = []
            kt = 0
            for p in reversed(cur):
                pt = token_count(p.text)
                if kt + pt > overlap:
                    break
                keep.insert(0, p)
                kt += pt
            cur, cur_tok = keep, kt
        cur.append(s)
        cur_tok += t
    if cur:
        chunks.append(cur)
    return chunks


def chunk_document(path: Path) -> list[Chunk]:
    blocks, _ = extract_blocks(path)
    chunks: list[Chunk] = []
    for si, (heading, units) in enumerate(split_sections(blocks)):
        for ci, group in enumerate(chunk_section(units)):
            chunks.append(Chunk(si, ci, heading, "\n".join(u.text for u in group),
                                min(u.page for u in group), max(u.page for u in group)))
    return chunks
