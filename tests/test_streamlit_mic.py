"""Regression: the mic widget returns a NEW object on every rerun; the same recording must be sent only once."""
import io
from pathlib import Path

import requests
import streamlit as st
from streamlit.testing.v1 import AppTest


def test_same_recording_is_submitted_once(monkeypatch):
    calls = {"voice": 0}

    class Resp:
        ok = True
        def __init__(self, d): self.d = d
        def json(self): return self.d

    monkeypatch.setattr(requests, "get", lambda url, **k: Resp([{"employee_id": "E102", "name": "Priya", "department": "Eng"}]
                                                                if "employees" in url else {"llm_ready": True}))

    def fake_post(url, **k):
        if "voice" in url:
            calls["voice"] += 1
            return Resp({"transcript": "hi", "answer": "ok", "citations": [], "audio_b64": None})
        return Resp({"answer": "x", "citations": []})

    class Mic(io.BytesIO):
        size = 5000
        def getvalue(self): return b"abc" * 1000

    monkeypatch.setattr(requests, "post", fake_post)
    monkeypatch.setattr(st, "audio_input", lambda *a, **k: Mic())
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "frontend" / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception and calls["voice"] == 1
    at.run(); at.run()
    assert calls["voice"] == 1
