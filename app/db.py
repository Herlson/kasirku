"""Database engine, session factory, and declarative base plumbing."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.config import DATABASE_URL

engine: Engine = create_engine(
    DATABASE_URL,
    # FastAPI hands requests to a thread pool, so the single SQLite connection
    # cannot be pinned to the creating thread.
    connect_args={"check_same_thread": False},
    future=True,
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    """SQLite ignores FOREIGN KEY constraints unless asked, per connection.

    Without this the FK columns are decorative and BR-7 (void restore) could
    write movements pointing at sales that do not exist.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a request-scoped session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. Fine at v1.0.0; a schema change later needs Alembic."""
    from app import models  # noqa: F401  (import registers the mappers)

    models.Base.metadata.create_all(bind=engine)