"""FastAPI backend: /login (demo), /chat (text), /voice (audio -> STT -> same pipeline -> TTS)."""
from __future__ import annotations

import base64
import logging
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.agent.graph import ask
from app.agent.llm import check_ollama
from app.database.connection import readonly_engine
from app.voice.speech_to_text import VoiceUnavailable, transcribe
from app.voice.text_to_speech import synthesize

log = logging.getLogger("nexus.api")
app = FastAPI(title="Nexus HR/IT Helpdesk", version="0.1.0")


@app.exception_handler(SQLAlchemyError)
async def _db_unavailable(request, exc):
    log.error("database error: %s", type(exc).__name__)
    return JSONResponse(status_code=503, content={"detail": "The employee database is temporarily unavailable. Please try again shortly."})


class ChatIn(BaseModel):
    employee_id: str = Field(pattern=r"^E\d{3,6}$")
    session_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12], max_length=64)
    message: str = Field(max_length=5000)


def _load_employee(employee_id: str) -> dict:
    """DEMO LOGIN ONLY: the UI selects a seeded employee. Not production authentication."""
    with readonly_engine().connect() as c:
        r = c.execute(text("SELECT employee_id,name,department,email,role,employment_status FROM employees "
                           "WHERE employee_id=:e"), {"e": employee_id}).first()
    if not r or r.employment_status != "active":
        raise HTTPException(403, "Unknown or inactive employee.")
    return {"id": r.employee_id, "name": r.name, "department": r.department, "email": r.email, "role": r.role}


@app.get("/health")
def health():
    ok, msg = check_ollama()
    return {"api": "ok", "llm_ready": ok, "llm_message": None if ok else msg}


@app.get("/employees")
def employees():
    """Demo-login list (IDs, names, departments only)."""
    with readonly_engine().connect() as c:
        rows = c.execute(text("SELECT employee_id,name,department FROM employees WHERE employment_status='active' "
                              "ORDER BY employee_id")).all()
    return [{"employee_id": r[0], "name": r[1], "department": r[2]} for r in rows]


def _run(employee_id: str, session_id: str, message: str) -> dict:
    emp = _load_employee(employee_id)
    try:
        res = ask(emp, session_id, message)
    except Exception:  # noqa: BLE001 - never expose internals
        log.exception("agent failure")
        return {"answer": "Sorry, something went wrong while handling your request. Please try again.",
                "citations": [], "intent": None, "flags": ["internal_error"], "tools_used": [], "retrieved": 0}
    return res


@app.post("/chat")
def chat(body: ChatIn):
    return {"session_id": body.session_id, **_run(body.employee_id, body.session_id, body.message)}


@app.post("/voice")
async def voice(employee_id: str = Form(...), session_id: str = Form(default=""), audio: UploadFile = File(...)):
    """Audio -> transcript -> EXACTLY the same /chat pipeline (same guardrails) -> redacted answer -> TTS."""
    import re
    if not re.fullmatch(r"E\d{3,6}", employee_id):
        raise HTTPException(422, "Invalid employee id.")
    session_id = session_id or uuid.uuid4().hex[:12]
    data = await audio.read()
    suffix = "." + (audio.filename or "a.wav").rsplit(".", 1)[-1][:5]
    try:
        transcript = await run_in_threadpool(transcribe, data, suffix)
    except VoiceUnavailable as e:
        return {"session_id": session_id, "transcript": "", "answer": str(e), "citations": [], "audio_b64": None,
                "flags": ["voice_error"]}
    if not transcript:
        msg = "I didn't catch anything. Please try again and speak clearly."
        return {"session_id": session_id, "transcript": "", "answer": msg, "citations": [], "audio_b64": None,
                "flags": ["empty_audio"]}
    # The agent uses asyncio.run() for MCP calls, so it must run in a worker thread, not on the event loop.
    res = await run_in_threadpool(_run, employee_id, session_id, transcript)
    audio_b64 = None
    try:
        wav = await run_in_threadpool(synthesize, res["answer"])   # TTS receives only the final, redacted text
        audio_b64 = base64.b64encode(wav).decode() if wav else None
    except VoiceUnavailable as e:
        res["flags"] = res.get("flags", []) + ["tts_error"]
        log.warning("tts failed: %s", e)
    return {"session_id": session_id, "transcript": transcript, **res, "audio_b64": audio_b64}
