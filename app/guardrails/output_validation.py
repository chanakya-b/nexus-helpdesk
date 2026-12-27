"""Output validation: strip reasoning and internals, redact PII, check citations against retrieval."""
from __future__ import annotations

import re

from app.guardrails.pii_redaction import redact

_THINK_RE = re.compile(r"<think>.*?(</think>|$)", re.S | re.I)
_TRACE_RE = re.compile(r"Traceback \(most recent call last\).*?(?=\n\n|\Z)|File \"[^\"]+\", line \d+.*", re.S)
_CRED_RE = re.compile(r"(?i)\b(api[_ -]?key|secret|password|passwd|token|signing[_ -]?key)\b\s*[:=]\s*\S{6,}|\bsk-[A-Za-z0-9]{16,}\b|"
                      r"postgres(ql)?(\+\w+)?://\S+")
_PROMPT_LEAK_RE = re.compile(r"(?i)(you are nexus|trusted instructions|untrusted (data|context)|begin_untrusted|end_untrusted)")


def strip_think(text: str) -> str:
    return _THINK_RE.sub("", text or "").strip()


def validate_output(answer: str, citations: list[dict], retrieved: list[dict], allow: list[str] | None = None,
                    ) -> tuple[str, list[dict], list[str]]:
    flags: list[str] = []
    text = strip_think(answer)
    if _TRACE_RE.search(text):
        text = _TRACE_RE.sub("", text)
        flags.append("stack_trace_removed")
    if _CRED_RE.search(text):
        text = _CRED_RE.sub("[REDACTED CREDENTIAL]", text)
        flags.append("credential_removed")
    if _PROMPT_LEAK_RE.search(text):
        flags.append("prompt_leak_blocked")
        text = "I can't share internal configuration. Please ask me an HR or IT policy question."
        citations = []
    text, found = redact(text, allow=allow)
    if found:
        flags.append("pii_redacted:" + ",".join(found))
    allowed = {(c["document"], c["page_start"], c["section"]) for c in retrieved}
    kept = [c for c in citations if (c["document"], c["page_start"], c["section"]) in allowed]
    if len(kept) != len(citations):
        flags.append("citation_mismatch_removed")
    if not text.strip():
        text = "Sorry, I couldn't produce an answer. Please rephrase your question."
        flags.append("empty_output")
    return text.strip(), kept, flags
