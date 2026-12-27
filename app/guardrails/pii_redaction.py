"""PII redaction: Presidio (email, phone, card, IP, SSN) plus regex for Aadhaar-, PAN- and SSN-style IDs."""
from __future__ import annotations

import re
import threading
from functools import lru_cache

_lock = threading.Lock()

_REGEXES = [
    ("AADHAAR", re.compile(r"\b[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}\b")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("SSN", re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")),
    ("CREDIT_CARD", re.compile(r"\b\d(?:[ -]?\d){12,18}\b")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("IP_ADDRESS", re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")),
    ("PHONE", re.compile(r"(?<![\w.])(?:\+\d{1,3}[ -]?)?(?:\(\d{2,4}\)[ -]?)?\d{3,5}[ -]\d{3,5}(?:[ -]\d{2,5})?(?![\w.])")),
]
_PRESIDIO_ENTITIES = ["EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD", "IP_ADDRESS", "US_SSN"]


@lru_cache
def _analyzer():
    from presidio_analyzer import AnalyzerEngine
    from presidio_analyzer.nlp_engine import NlpEngineProvider

    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy", "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]}).create_engine()
    return AnalyzerEngine(nlp_engine=nlp, supported_languages=["en"])


def _luhn_ok(digits: str) -> bool:
    ds = [int(d) for d in digits][::-1]
    return len(ds) >= 13 and sum(d if i % 2 == 0 else (d * 2 - 9 if d * 2 > 9 else d * 2) for i, d in enumerate(ds)) % 10 == 0


def redact(text: str, allow: list[str] | None = None) -> tuple[str, list[str]]:
    """Return (redacted_text, entity_types_found). Values in `allow` (e.g. the authenticated employee's own
    email) are left intact; internal identity is kept separate from display text by the caller."""
    if not text:
        return text, []
    allow_set = {a.lower() for a in (allow or []) if a}
    spans: list[tuple[int, int, str]] = []
    for name, rx in _REGEXES:
        for m in rx.finditer(text):
            val = m.group(0)
            if name == "CREDIT_CARD" and not _luhn_ok(re.sub(r"\D", "", val)):
                continue
            if val.lower() in allow_set:
                continue
            spans.append((m.start(), m.end(), name))
    with _lock:
        for r in _analyzer().analyze(text=text, language="en", entities=_PRESIDIO_ENTITIES, score_threshold=0.5):
            val = text[r.start:r.end]
            if val.lower() in allow_set:
                continue
            if r.entity_type == "PHONE_NUMBER" and not re.search(r"\d{3}", val):
                continue
            spans.append((r.start, r.end, r.entity_type))
    if not spans:
        return text, []
    spans.sort(key=lambda s: (s[0], -(s[1] - s[0])))
    merged: list[tuple[int, int, str]] = []
    for s in spans:
        if merged and s[0] < merged[-1][1]:
            if s[1] > merged[-1][1]:
                merged[-1] = (merged[-1][0], s[1], merged[-1][2])
            continue
        merged.append(s)
    out, pos = [], 0
    for a, b, kind in merged:
        out.append(text[pos:a])
        out.append(f"[REDACTED {kind}]")
        pos = b
    out.append(text[pos:])
    return "".join(out), sorted({k for _, _, k in merged})
