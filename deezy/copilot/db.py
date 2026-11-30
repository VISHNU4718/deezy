"""SQLAlchemy engine and session. DATABASE_URL comes from the environment."""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.pool import NullPool, StaticPool

Base = declarative_base()

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def database_url() -> str:
    url = (os.environ.get("DATABASE_URL") or "").strip()
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


def configured() -> bool:
    return bool(database_url()) or not os.environ.get("VERCEL")


def _default_sqlite_url() -> str:
    path = os.environ.get("DEEZY_COPILOT_DB", "data/deezy_copilot.db")
    if path.startswith("sqlite:"):
        return path
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    return "sqlite:///" + os.path.abspath(path)


def get_url() -> str:
    return database_url() or _default_sqlite_url()


def get_engine() -> Engine:
    global _engine, _SessionLocal
    if _engine is not None:
        return _engine
    url = get_url()
    kwargs: dict = {"future": True, "pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
    elif os.environ.get("VERCEL"):
        kwargs["poolclass"] = NullPool
    _engine = create_engine(url, **kwargs)
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, future=True)
    return _engine


def get_session() -> Generator[Session, None, None]:
    get_engine()
    assert _SessionLocal is not None
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """Create tables if they are missing (dev, tests, first SQLite run). Prefer Alembic in production."""
    from deezy.copilot import models as _models  # noqa: F401

    engine = get_engine()
    Base.metadata.create_all(bind=engine)


def reset_engine() -> None:
    """Used by tests that need a fresh engine."""
    global _engine, _SessionLocal
    if _engine is not None:
        _engine.dispose()
    _engine = None
    _SessionLocal = None


def schema_ready() -> bool:
    if not configured() and os.environ.get("VERCEL"):
        return False
    try:
        return inspect(get_engine()).has_table("users")
    except Exception:
        return False
