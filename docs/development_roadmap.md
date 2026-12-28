# Roadmap

| Item | Status |
|---|---|
| RAG over 7 policy PDFs with citations | DONE (tested) |
| MCP server + client, signed identity, authorization | DONE (tested) |
| Guardrails: injection, PII, scope, output validation | DONE (tested; pattern matching is one layer, see README limitations) |
| Voice (faster-whisper + Kokoro) | DONE (tested via TTS->STT round trip and Streamlit file upload; live microphone UNTESTED) |
| Streamlit + FastAPI | DONE (text and uploaded-audio flows exercised in a real browser) |
| Ticket creation (`create_ticket`, writes to PostgreSQL via `nexus_ticket_writer`) | DONE (tested). monday.com integration not built |
| Docker Compose | DONE (built and run with Colima; stack verified end to end) |
| Larger evaluation suite (beyond pytest + 10 demo questions) | PENDING |
| Demo recording (Loom) | PENDING (needs a human; see README for the script) |
| TF-IDF intent classifier, PostgreSQL checkpointer, real authentication/SSO | PENDING |
