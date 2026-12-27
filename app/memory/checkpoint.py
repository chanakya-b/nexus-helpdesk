"""Conversation memory: LangGraph checkpointer behind an interface (SQLite now, PostgreSQL swappable).
Thread ID = {employee_id}:{session_id}, so different employees never share history.
Conversation memory is separate from ChromaDB."""
from __future__ import annotations

import sqlite3
from typing import Callable

from langgraph.checkpoint.sqlite import SqliteSaver

from app.config import get_settings


def thread_id(employee_id: str, session_id: str) -> str:
    return f"{employee_id}:{session_id}"


def _sqlite_checkpointer():
    path = get_settings().path(get_settings().checkpoint_db)
    path.parent.mkdir(parents=True, exist_ok=True)
    return SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))


_FACTORY: Callable[[], object] = _sqlite_checkpointer


def get_checkpointer():
    """Swap `_FACTORY` (e.g. for langgraph-checkpoint-postgres) without touching the graph."""
    return _FACTORY()
