"""SQLAlchemy engine, session factory, and request-scoped dependency."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from config.settings import settings

engine_kwargs: dict[str, object] = {"future": True}
connect_args: dict[str, object] = {}

if settings.database_url.startswith("sqlite"):
    # FastAPI's threadpool and TestClient may touch a session from different threads.
    connect_args["check_same_thread"] = False
    if ":memory:" in settings.database_url or settings.database_url in {"sqlite://", "sqlite:///"}:
        # Keep one shared connection so every request sees the same in-memory schema.
        engine_kwargs["poolclass"] = StaticPool

engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    **engine_kwargs,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    future=True,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped SQLAlchemy session.

    Yields:
        Session: Database session that is closed after the request completes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
