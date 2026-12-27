"""Engine factories. Each DB role gets its own engine; credentials come from .env."""
from __future__ import annotations

from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

from app.config import get_settings


@lru_cache
def readonly_engine() -> Engine:
    return create_engine(get_settings().readonly_url, pool_pre_ping=True, pool_size=3)


@lru_cache
def ticket_writer_engine() -> Engine:
    return create_engine(get_settings().ticket_writer_url, pool_pre_ping=True, pool_size=2)


def admin_engine(database: str | None = None, **kw) -> Engine:
    s = get_settings()
    url = s.admin_url if database is None else s.admin_url.rsplit("/", 1)[0] + "/" + database
    return create_engine(url, **kw)
