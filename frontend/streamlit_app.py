"""Nexus HR/IT Helpdesk: simple Streamlit UI on top of the FastAPI backend."""
from __future__ import annotations

import base64
import hashlib
import os
import uuid

import requests
import streamlit as st

BACKEND = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Nexus HR/IT Helpdesk", page_icon="💬")
st.title("Nexus HR/IT Helpdesk")
st.caption("Northstar Technologies (fictional demo company). Ask about HR/IT policies or your own employee records, "
           "by typing or speaking.")


@st.cache_data(ttl=60)
def employees():
    return requests.get(f"{BACKEND}/employees", timeout=10).json()


try:
    emps = employees()
except Exception:  # noqa: BLE001
    st.error("The helpdesk backend is not reachable. Please start it and refresh.")
    st.stop()

with st.sidebar:
    st.warning("Demo login, not production authentication. Pick any seeded (fictional) employee.")
    label = {f"{e['employee_id']} - {e['name']} ({e['department']})": e["employee_id"] for e in emps}
    emp_id = label[st.selectbox("Signed in as", list(label))]
    health = requests.get(f"{BACKEND}/health", timeout=10).json() if True else {}
    if not health.get("llm_ready"):
        st.error(health.get("llm_message") or "Language model not ready.")
    st.info("To raise a ticket, just ask, e.g. \"Create a ticket: my VPN won't connect\".")

# Separate state per employee
store = st.session_state.setdefault("chats", {})
chat = store.setdefault(emp_id, {"session_id": uuid.uuid4().hex[:12], "messages": [], "audio_seen": None})


def render_citations(cites):
    if cites:
        with st.expander("Sources"):
            for c in cites:
                pages = f"p.{c['page_start']}" if c["page_start"] == c["page_end"] else f"pp.{c['page_start']}-{c['page_end']}"
                st.markdown(f"- **{c['document']}** ({c['policy_id']}), {pages}, section: {c['section']}")


for m in chat["messages"]:
    with st.chat_message(m["role"]):
        st.write(m["content"])
        if m.get("audio"):
            st.audio(base64.b64decode(m["audio"]), format="audio/wav")
        render_citations(m.get("citations"))


def handle_text(text: str):
    chat["messages"].append({"role": "user", "content": text})
    r = requests.post(f"{BACKEND}/chat", json={"employee_id": emp_id, "session_id": chat["session_id"],
                                               "message": text}, timeout=300)
    d = r.json() if r.ok else {"answer": "Sorry, something went wrong. Please try again.", "citations": []}
    chat["messages"].append({"role": "assistant", "content": d["answer"], "citations": d.get("citations")})


def handle_audio(data: bytes, name: str):
    r = requests.post(f"{BACKEND}/voice", data={"employee_id": emp_id, "session_id": chat["session_id"]},
                      files={"audio": (name, data)}, timeout=600)
    d = r.json() if r.ok else {"answer": "Sorry, voice failed. Please try again or type.", "transcript": ""}
    if d.get("transcript"):
        chat["messages"].append({"role": "user", "content": f"🎤 {d['transcript']}"})
    chat["messages"].append({"role": "assistant", "content": d["answer"], "citations": d.get("citations"),
                             "audio": d.get("audio_b64")})


mic = st.audio_input("Ask by voice") if hasattr(st, "audio_input") else None
up = st.file_uploader("...or upload an audio file", type=["wav", "mp3", "m4a", "ogg", "flac"])
if mic is not None and mic.size > 0:
    # Streamlit creates a NEW UploadedFile object on every rerun, so id(mic) is not stable and caused an endless
    # record -> answer -> rerun loop. Identify a recording by its content digest instead.
    mic_bytes = mic.getvalue()
    digest = hashlib.sha256(mic_bytes).hexdigest()
    if chat["audio_seen"] != digest:
        chat["audio_seen"] = digest
        with st.spinner("Listening and thinking..."):
            handle_audio(mic_bytes, "mic.wav")
        st.rerun()
if up is not None and st.button("Send audio file"):
    with st.spinner("Transcribing and thinking..."):
        handle_audio(up.getvalue(), up.name)
    st.rerun()

if prompt := st.chat_input("Ask an HR or IT question"):
    with st.spinner("Thinking..."):
        handle_text(prompt)
    st.rerun()
