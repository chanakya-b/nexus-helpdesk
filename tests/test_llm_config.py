import httpx
import pytest

from app.agent import llm
from app.config import get_settings


def test_model_comes_from_config_only(monkeypatch):
    sent = {}

    class R:
        status_code = 200
        text = ""
        def raise_for_status(self): pass
        def json(self): return {"message": {"content": "<think>x</think>ok"}}

    monkeypatch.setattr(httpx, "post", lambda url, json=None, **k: (sent.update(json), R())[1])
    for name in ("model-a:1b", "model-b:7b"):
        monkeypatch.setenv("OLLAMA_MODEL", name)
        get_settings.cache_clear()
        assert llm.chat([{"role": "user", "content": "hi"}]) == "ok"
        assert sent["model"] == name and sent["think"] is False
    get_settings.cache_clear()


def test_missing_model_gives_helpful_message(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "definitely-not-installed:1b")
    get_settings.cache_clear()
    ok, msg = llm.check_ollama()
    get_settings.cache_clear()
    if "not reachable" in msg:
        pytest.skip("Ollama not running")
    assert not ok and "ollama pull definitely-not-installed:1b" in msg and "never downloads" in msg
