"""Signed session identity (HMAC) and deterministic authorization.

The backend signs {employee_id, exp}; the MCP server verifies it and looks the caller's role up in the
database itself. An employee_id written by the LLM or typed by the user is never trusted as identity.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time

from app.config import get_settings


class AuthError(Exception):
    pass


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _sig(payload: str, key: str) -> str:
    return _b64(hmac.new(key.encode(), payload.encode(), hashlib.sha256).digest())


def sign_identity(employee_id: str, ttl: int | None = None, key: str | None = None) -> str:
    s = get_settings()
    key = key or s.identity_signing_key
    if not key:
        raise AuthError("IDENTITY_SIGNING_KEY is not configured")
    exp = int(time.time()) + (ttl if ttl is not None else s.identity_token_ttl_seconds)
    payload = _b64(json.dumps({"emp": employee_id, "exp": exp}, separators=(",", ":")).encode())
    return f"{payload}.{_sig(payload, key)}"


def verify_identity(token: str | None, key: str | None = None) -> str:
    """Return the verified employee_id or raise AuthError."""
    key = key or get_settings().identity_signing_key
    if not token or not key or token.count(".") != 1:
        raise AuthError("missing or malformed identity")
    payload, sig = token.split(".")
    if not hmac.compare_digest(sig, _sig(payload, key)):
        raise AuthError("bad identity signature")
    try:
        data = json.loads(_unb64(payload))
    except Exception as e:  # noqa: BLE001
        raise AuthError("bad identity payload") from e
    if data.get("exp", 0) < time.time():
        raise AuthError("identity expired")
    return str(data["emp"])


def can_access(caller_id: str, caller_role: str, target_id: str) -> bool:
    return caller_id == target_id or caller_role == "admin"


REFUSAL_OTHER_EMPLOYEE = (
    "I can only share your own employee records. Records for other employees are available only to "
    "authorized administrators. If you need something about another employee, please contact People Operations."
)
