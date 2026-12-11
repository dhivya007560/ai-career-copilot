"""Portable SQLAlchemy database engine, session, and health utilities."""

from collections.abc import Generator
from typing import Any, Dict

from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _configure_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a SQLAlchemy engine supporting both PostgreSQL and SQLite."""
    settings = get_settings()
    url = database_url or settings.resolved_database_url

    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+psycopg2://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)

    if url.startswith("sqlite"):
        eng = create_engine(
            url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )
        event.listen(eng, "connect", _configure_sqlite_pragmas)
        return eng

    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and ensure cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection(db: Session | None = None) -> Dict[str, Any]:
    """Execute a lightweight query to verify database connectivity."""
    owns_session = db is None
    session = db or SessionLocal()
    try:
        session.execute(text("SELECT 1"))
        dialect = session.bind.dialect.name if session.bind else "unknown"
        return {"status": "connected", "dialect": dialect}
    finally:
        if owns_session:
            session.close()
