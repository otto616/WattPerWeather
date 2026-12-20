"""Database engine, sessions and small dialect-aware helpers.

PostgreSQL in every deployment; SQLite only in the automated tests. The
helpers below keep the code identical for both.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def build_engine(url: str, pool_size: int = 10, max_overflow: int = 20) -> Engine:
    if url.startswith("sqlite"):
        # In-memory SQLite (unit tests) must share one connection; a file gets a real pool.
        in_memory = url in ("sqlite://", "sqlite:///:memory:")
        return create_engine(url, connect_args={"check_same_thread": False},
                             **({"poolclass": StaticPool} if in_memory else {}))
    return create_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=True,  # survive a database restart (failure scenario)
        pool_recycle=1800,
        connect_args={"connect_timeout": 5},
    )


def init_engine(url: str, pool_size: int = 10, max_overflow: int = 20) -> Engine:
    global _engine, _SessionLocal
    _engine = build_engine(url, pool_size, max_overflow)
    _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        raise RuntimeError("Database engine not initialised")
    return _engine


def session_factory() -> sessionmaker[Session]:
    if _SessionLocal is None:
        raise RuntimeError("Database engine not initialised")
    return _SessionLocal


@contextmanager
def session_scope() -> Iterator[Session]:
    """Transactional scope for background work (ETLs, scheduler, flushers)."""
    session = session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def create_schema(retries: int = 30, delay: float = 2.0) -> None:
    """Create tables, waiting for the database to accept connections."""
    from wpw.core import models  # noqa: F401  (register the models)

    engine = get_engine()
    for attempt in range(1, retries + 1):
        try:
            Base.metadata.create_all(engine)
            return
        except Exception as exc:  # pragma: no cover - depends on container start order
            if attempt == retries:
                raise
            logger.warning("database not ready, retrying", extra={"attempt": attempt, "error": str(exc)})
            time.sleep(delay)


def ping(session: Session) -> float:
    """Run a trivial query and return its latency in milliseconds."""
    start = time.perf_counter()
    session.execute(text("SELECT 1"))
    return round((time.perf_counter() - start) * 1000, 2)


def upsert(session: Session, model, rows: Sequence[dict], key_columns: Sequence[str]) -> int:
    """Insert rows or update them when the natural key already exists.

    This is what makes every ETL idempotent: running it twice updates the same
    rows instead of creating duplicates.
    """
    if not rows:
        return 0
    dialect = session.get_bind().dialect.name
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    else:
        from sqlalchemy.dialects.sqlite import insert
    update_columns = [c for c in rows[0] if c not in key_columns]
    chunk = 1000
    for start in range(0, len(rows), chunk):
        statement = insert(model).values(list(rows[start : start + chunk]))
        statement = statement.on_conflict_do_update(
            index_elements=list(key_columns),
            set_={c: getattr(statement.excluded, c) for c in update_columns},
        )
        session.execute(statement)
    return len(rows)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def aware(value: datetime | None) -> datetime | None:
    """SQLite returns naive datetimes; treat them as UTC."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def iso(value: datetime | None) -> str | None:
    value = aware(value)
    return value.isoformat() if value else None
