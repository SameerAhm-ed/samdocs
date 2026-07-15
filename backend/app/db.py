"""Database engine/session wiring plus pgvector bootstrap.

Importing this module does not require a live database; the engine is created
lazily so tests that never touch Postgres stay fully offline.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from .config import Settings, get_settings
from .models import Base

_engine: Optional[Engine] = None
_SessionLocal: Optional[sessionmaker] = None


def init_engine(settings: Optional[Settings] = None) -> Engine:
    """Create the engine + ensure the pgvector extension and tables exist."""
    global _engine, _SessionLocal
    settings = settings or get_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is not set; cannot connect to Postgres.")

    _engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)

    with _engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(_engine)

    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    return _engine


def get_session() -> Session:
    if _SessionLocal is None:
        init_engine()
    assert _SessionLocal is not None
    return _SessionLocal()
