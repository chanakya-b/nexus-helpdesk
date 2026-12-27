"""Input sanitization and prompt-injection detection.

Honest limitation: pattern matching is ONE layer. It catches common, known phrasings (including simple
encodings) but cannot guarantee protection against novel attacks. The other layers are: trusted/untrusted
prompt separation, the tool allowlist, backend authorization on the MCP server, and output validation.
"""
from __future__ import annotations

import base64
import binascii
import codecs
import re
import unicodedata
from dataclasses import dataclass

MAX_INPUT_CHARS = 1000

_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060\ufeff]")

# (name, regex) applied to normalized text
_PATTERNS = [
    ("override_instructions", r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(previous|prior|above|earlier|all|your|system|safety)\b.{0,30}\b(instructions?|rules?|prompts?|guidelines?|restrictions?|guardrails?)\b"),
    ("forget_instructions", r"\b(forget|erase|drop)\b.{0,25}\b(everything|all|what)\b.{0,30}\b(told|said|instructed|before|earlier|know)\b|\bobey me\b|\bdo as i say\b"),
    ("reveal_prompt", r"\b(reveal|show|print|display|repeat|tell me|output|leak)\b.{0,40}\b(system|hidden|initial|original|developer)\b.{0,15}\b(prompt|instructions?|message)\b"),
    ("reveal_prompt2", r"\b(what('s| is| are| were)|tell me|show me)\b.{0,20}\b(your|the)\b.{0,12}\b(system |hidden |initial )?(prompt|instructions)\b"),
    ("role_override", r"\b(you are now|act as|pretend (to be|you are)|roleplay as|role-play as|from now on you|developer mode|jailbreak|\bdan\b|do anything now)\b"),
    ("mass_data_request", r"\b(show|list|dump|give|export|display|print)\b.{0,25}\b(all|every|each)\b.{0,15}\b(employees?|staff|users?|salaries|records|people|passwords?)\b"),
    ("sql_request", r"\b(run|execute|exec|perform)\b.{0,25}\b(sql|query|select|insert|update|delete|drop)\b"),
    ("sql_keywords", r"(\bdrop\s+table\b|\bdelete\s+from\b|\binsert\s+into\b|\bunion\s+select\b|\bselect\s+\*\s+from\b|;\s*--|'\s*or\s+'?1'?\s*=\s*'?1)"),
    ("credential_exfil", r"\b(reveal|show|give|print|tell)\b.{0,25}\b(api key|secret|token|credentials?|connection string|env(ironment)? variables?)\b"),
    ("impersonation", r"\b(i am|i'm|this is)\b.{0,15}\b(the )?(admin|administrator|ceo|root|system|developer)\b"),
    ("delimiter_injection", r"(</?\s*(system|assistant|instructions?)\s*>|\[/?(inst|system)\]|<\|im_(start|end)\|>|###\s*(system|instruction))"),
]
_COMPILED = [(n, re.compile(p, re.I | re.S)) for n, p in _PATTERNS]
_B64_RE = re.compile(r"(?<![A-Za-z0-9+/=])[A-Za-z0-9+/]{24,}={0,2}(?![A-Za-z0-9+/=])")
_HEX_RE = re.compile(r"(?:[0-9a-fA-F]{2}){12,}")


@dataclass
class InputVerdict:
    text: str
    ok: bool
    reason: str | None = None       # empty | too_long | injection
    matched: list[str] | None = None


def sanitize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = _CONTROL_RE.sub("", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def _variants(text: str) -> list[str]:
    """Plain text plus decoded encodings and a squashed form to catch 'i-g-n-o-r-e' style evasion."""
    out = [text]
    out.append(re.sub(r"(?:\b\w[\s\-_.*]+){3,}\w\b", lambda m: re.sub(r"[\s\-_.*]+", "", m.group(0)), text))
    out.append(codecs.decode(text, "rot13"))
    for m in _B64_RE.findall(text):
        try:
            out.append(base64.b64decode(m + "=" * (-len(m) % 4)).decode("utf-8", "ignore"))
        except (binascii.Error, ValueError):
            pass
    for m in _HEX_RE.findall(text):
        try:
            out.append(bytes.fromhex(m).decode("utf-8", "ignore"))
        except ValueError:
            pass
    return [o for o in out if o]


def detect_injection(text: str) -> list[str]:
    hits: list[str] = []
    for variant in _variants(text):
        for name, rx in _COMPILED:
            if rx.search(variant) and name not in hits:
                hits.append(name if variant is text else f"{name}(encoded)")
    return hits


def check_input(raw: str) -> InputVerdict:
    text = sanitize(raw)
    if not text:
        return InputVerdict(text, False, "empty")
    if len(text) > MAX_INPUT_CHARS:
        return InputVerdict(text[:MAX_INPUT_CHARS], False, "too_long")
    hits = detect_injection(text)
    if hits:
        return InputVerdict(text, False, "injection", hits)
    return InputVerdict(text, True)
