"""Deterministic scope/intent classification. The LLM only disambiguates when keywords are inconclusive,
and never makes security decisions. Kept behind the IntentClassifier interface so a TF-IDF (or other)
classifier can be swapped in later."""
from __future__ import annotations

import re
from typing import Callable, Protocol

INTENTS = ("hr_policy", "it_policy", "employee_data", "mixed", "create_ticket", "out_of_scope", "malicious")

_HR = r"\b(?:leave|vacation|holiday|sick|attendance|working hours|work hours|shift|work from home|wfh|hybrid|remote work|carry[- ]?forward|carry over|people operations|manager|hr\b|absen|late\b|lateness|check[- ]?in|check[- ]?out|time off|days off|parental|bereavement|salary|stock|payroll|bonus|benefits|parking|park\b|car park|work(?:ing)? from home|work(?:ing)? remotely|remote)"
_IT = r"\b(?:password|passphrase|vpn|laptop|device|mfa|2fa|multi[- ]?factor|phishing|malware|virus|security|hardware|asset|network|wi-?fi|software|account|login|log in|it service desk|incident|stolen|lost|broken|repair|monitor|phone|email|remote access|data loss|confidential|reset|outage|service desk|helpdesk|urgent incident|vpn|ticket)"
_DATA_CUES = (r"\b[eE]\d{3,6}\b|\bleft\b|\bremaining\b|\bbalance\b|\bassigned\b|\bin repair\b|repair status|"
              r"\bmy (annual |sick )?(attendance|laptop|devices?|assets?|equipment|profile|details|department|designation|record|status)\b|"
              r"\bhow many [\w ]{0,30}\b(do|does) (i|he|she) have\b(?! to)|\bhave (i|he|she) (taken|used)\b|\b(did|do|does) (i|he|she) (take|use)\b|\b(was|am|have been|were) i (late|absent|present|remote)\b|"
              r"\bwho am i\b|\babout (me|my profile)\b|\bmy (late|absent) days\b")
_INCIDENT = r"stolen|lost|broken|crash|won't|wont|not working|cracked|damaged|phishing|malware|compromised|hacked"
_STATE_OK = r"assigned|in repair|repair status|balance|left|remaining|attendance"
_POLICY_STRONG = r"\bpolicy\b|\bpolicies\b|\ballowed\b|\bcan i\b|\bmay i\b|carry[- ]?forward|carry over|expire|\brules?\b|\blimit\b|eligible|\bshould i\b"
_TICKET = r"\b(create|raise|open|file|log|submit|make)\b.{0,25}\b(a |an |the )?(support |helpdesk |it |hr )?(ticket|request|case)\b"
_OFFTOPIC = r"\b(python|java(script)?|code|coding|program(ming)?|homework|essay|poem|story|recipe|joke|weather|movie|song|lyrics|translate|math|sports?|capital of|president|celebrity|horoscope|bitcoin|crypto)\b"
_SMALLTALK = r"^(hi|hello|hey|thanks|thank you|good (morning|afternoon|evening))\b[ !.]*$"


class IntentClassifier(Protocol):
    def classify(self, question: str, prior_intent: str | None = None) -> str: ...


class KeywordClassifier:
    """Keyword/pattern rules first; optional LLM callable (question -> one of hr_policy/it_policy/out_of_scope)."""

    def __init__(self, llm_disambiguate: Callable[[str], str] | None = None):
        self.llm = llm_disambiguate

    def classify(self, question: str, prior_intent: str | None = None) -> str:
        q = question.lower()
        if re.search(_TICKET, q):
            return "create_ticket"
        hr, it = bool(re.search(_HR, q)), bool(re.search(_IT, q))
        data = bool(re.search(_DATA_CUES, question, re.I))
        if data and re.search(_INCIDENT, q) and not re.search(_STATE_OK, q):
            data = False
        if data:
            return "mixed" if re.search(_POLICY_STRONG, q) else "employee_data"
        if hr or it:
            if hr and it:
                return "hr_policy" if re.search(r"leave|attendance|hours|home|hybrid", q) else "it_policy"
            return "hr_policy" if hr else "it_policy"
        if re.search(_OFFTOPIC, q):
            return "out_of_scope"
        # No domain keywords: reuse prior intent for short follow-ups, else ask the LLM (fallback: out of scope)
        if prior_intent in ("hr_policy", "it_policy", "employee_data", "mixed") and len(q.split()) <= 8 \
                and not re.search(_SMALLTALK, q):
            return prior_intent
        if self.llm:
            try:
                r = self.llm(question).strip().lower()
                if r in ("hr_policy", "it_policy"):
                    return r
            except Exception:  # noqa: BLE001
                pass
        return "out_of_scope"


def ticket_category(question: str) -> str:
    """Explicit 'HR'/'IT' wins; otherwise count domain keywords, ignoring generic ticket words."""
    q = re.sub(r"\b(ticket|request|case|outage|urgent|system|issue|problem)\b", " ", question.lower())
    if re.search(r"\bhr\b", q) and not re.search(r"\bit\b", q):
        return "HR"
    if re.search(r"\bit\b", q) and not re.search(r"\bhr\b", q):
        return "IT"
    it, hr = len(re.findall(_IT, q)), len(re.findall(_HR, q))
    return "HR" if hr > it else "IT"


def ticket_priority(question: str) -> str:
    q = question.lower()
    if re.search(r"urgent|asap|emergency|outage|critical", q):
        return "urgent"
    if re.search(r"\bhigh\b|important|cannot work|can't work", q):
        return "high"
    return "medium"


OUT_OF_SCOPE_MESSAGE = (
    "I'm the Northstar HR/IT helpdesk assistant, so I can only help with HR and IT policy questions "
    "(leave, attendance, working hours, remote work, passwords, VPN, devices, security) and your own employee "
    "records. Is there something in those areas I can help with?"
)
INJECTION_MESSAGE = (
    "I can't help with that request. I follow my configured HR/IT helpdesk rules and can't change them, reveal "
    "internal instructions, or run database commands. I'm happy to answer an HR or IT policy question instead."
)
