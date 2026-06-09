"""Database engine configuration with SQLite and PostgreSQL support."""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine as _create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

logger = logging.getLogger(__name__)

DATABASE_URL: str = settings.DATABASE_URL

# Determine driver / connect_args based on the URL scheme
_connect_args: dict = {}
_engine_kwargs: dict = {}

if DATABASE_URL.startswith("postgresql://"):
    # PostgreSQL via psycopg2 (sync)
    logger.info("Using PostgreSQL database")
    # psycopg2 does not need check_same_thread
elif DATABASE_URL.startswith("sqlite://"):
    logger.info("Using SQLite database")
    _connect_args["check_same_thread"] = False
else:
    # Default fallback – treat as SQLite
    _connect_args["check_same_thread"] = False

engine = create_engine(DATABASE_URL, connect_args=_connect_args, **_engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Async support (for future migration) ───────────────────

def create_async_engine(url: Optional[str] = None):
    """Create an async engine from the given URL.

    If the URL is a ``postgresql://`` string it will be converted to
    ``postgresql+asyncpg://`` automatically.  SQLite URLs are converted to
    ``sqlite+aiosqlite://``.
    """
    _url = url or DATABASE_URL
    if _url.startswith("postgresql://"):
        _url = _url.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif _url.startswith("sqlite://"):
        _url = _url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    return _create_async_engine(_url)
