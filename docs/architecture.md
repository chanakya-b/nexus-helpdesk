# Architecture

```
Employee -> Streamlit -> FastAPI -> Input security -> LangGraph agent -> [RAG | MCP client -> MCP server -> PostgreSQL | create_ticket]
                                                                       -> LLM response -> Output security -> text and TTS
Voice audio -> faster-whisper (STT) -> exactly the same /chat pipeline (no separate voice agent)
```

## Graph
`validate_input -> security_check -> classify_intent -> route -> (rag_retrieve | mcp_tools | both | refuse) -> generate_response -> validate_output`

* **Intents:** hr_policy, it_policy, employee_data, mixed (RAG then MCP), create_ticket, out_of_scope, malicious.
* **Routing/authorization are deterministic code.** Keyword/pattern rules classify; the LLM only disambiguates when no rule fires and may only answer hr_policy / it_policy (anything else = out of scope). The classifier sits behind `IntentClassifier` so a TF-IDF model can replace it.
* **The LLM never writes SQL or decides who may see what.** MCP calls are planned by code (`app/agent/routing.py`).

## Trust boundaries
1. Backend loads the employee (demo login) and signs `{employee_id, exp}` with HMAC (`IDENTITY_SIGNING_KEY`).
2. The signature travels in the `X-Nexus-Identity` header of every MCP call. The MCP server verifies it, looks the caller's role up in PostgreSQL, and decides. The `employee_id` argument (written by code from the user's words) is never trusted as identity.
3. DB roles: `nexus_readonly` (SELECT on 4 tables) for read tools; `nexus_ticket_writer` (INSERT/SELECT on tickets, SELECT on employees for the FK) for `create_ticket`.
4. Retrieved policy text and tool results are wrapped in `BEGIN_UNTRUSTED ... END_UNTRUSTED`; citations are built in code from chunk metadata.

## Memory
LangGraph state + SQLite checkpointer (`app/memory/checkpoint.py`, swappable). Thread id `{employee_id}:{session_id}`. Only the last 6 messages reach the LLM; stored history contains redacted text only. Separate from ChromaDB.

## RAG
PyMuPDF blocks -> strip header/footer -> section detection (`N. Title` with N == next expected number, not ending in punctuation, so numbered steps are never headings) -> recursive chunking (paragraphs, then sentences) at ~450 tokens / 80 overlap measured with the bge tokenizer (bge-small truncates at 512) -> bge-small-en-v1.5 embeddings -> ChromaDB (cosine). Threshold calibration: `docs/rag_calibration.md`.
