"""LLM access (Ollama). The model name comes from config only; business logic never names a model."""
from __future__ import annotations

import httpx

from app.config import get_settings
from app.guardrails.output_validation import strip_think


class LLMUnavailable(Exception):
    """Raised with a user-safe setup message."""


def setup_message(model: str, base_url: str, reason: str) -> str:
    return (f"{reason}\nTo set up the language model:\n  1. Install Ollama: https://ollama.com/download\n"
            f"  2. Start it (`ollama serve`)\n  3. Run: ollama pull {model}\n"
            f"The app never downloads models automatically. (Configured: OLLAMA_MODEL={model}, {base_url})")


def check_ollama() -> tuple[bool, str]:
    """Is Ollama reachable and is the configured model installed?"""
    s = get_settings()
    try:
        r = httpx.get(f"{s.ollama_base_url}/api/tags", timeout=5)
        r.raise_for_status()
    except Exception:  # noqa: BLE001
        return False, setup_message(s.ollama_model, s.ollama_base_url, "Ollama is not reachable.")
    names = {m["name"] for m in r.json().get("models", [])}
    want = s.ollama_model
    if want in names or (":" not in want and f"{want}:latest" in names):
        return True, "ok"
    return False, setup_message(want, s.ollama_base_url, f"The model '{want}' is not installed.")


def chat(messages: list[dict], temperature: float = 0.0, max_tokens: int = 400) -> str:
    s = get_settings()
    body = {"model": s.ollama_model, "messages": messages, "stream": False, "think": False,
            "options": {"temperature": temperature, "num_predict": max_tokens, "num_ctx": 4096}}
    try:
        r = httpx.post(f"{s.ollama_base_url}/api/chat", json=body, timeout=180)
        if r.status_code == 404 or (r.status_code == 400 and "think" in r.text.lower()):
            # model/server without `think` support: fall back to the /no_think soft switch
            body.pop("think")
            body["messages"] = messages[:-1] + [{**messages[-1], "content": messages[-1]["content"] + " /no_think"}]
            r = httpx.post(f"{s.ollama_base_url}/api/chat", json=body, timeout=180)
        if r.status_code == 404:
            raise LLMUnavailable(setup_message(s.ollama_model, s.ollama_base_url,
                                               f"The model '{s.ollama_model}' is not installed."))
        r.raise_for_status()
    except httpx.HTTPStatusError as e:
        detail = ""
        try:
            detail = e.response.json().get("error", "")[:160]
        except Exception:  # noqa: BLE001
            pass
        raise LLMUnavailable("The language model could not generate a reply (Ollama returned an error"
                             + (f": {detail}" if detail else "") + "). This is usually low memory: close other "
                             "apps or choose a smaller OLLAMA_MODEL, then try again.") from e
    except httpx.TimeoutException as e:
        raise LLMUnavailable("The language model took too long to reply. Please try again.") from e
    except httpx.HTTPError as e:
        raise LLMUnavailable(setup_message(s.ollama_model, s.ollama_base_url, "Ollama is not reachable.")) from e
    return strip_think(r.json()["message"]["content"])
