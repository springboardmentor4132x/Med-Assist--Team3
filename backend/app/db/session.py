"""SQLAlchemy engine and session factory supporting PostgreSQL and local SQLite."""

from datetime import datetime, timezone
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Normalize naive datetimes returned by SQLite into timezone-aware timezone.utc datetimes."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def create_db_engine(database_url: str | None = None):
    """Create a configured SQLAlchemy engine for PostgreSQL or SQLite."""
    url = database_url or get_settings().DATABASE_URL
    # Managed Postgres providers commonly supply URLs without a driver name.
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgres://")
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url.removeprefix("postgresql://")
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    options = {}
    if os.environ.get("VERCEL") == "1" and url.startswith("postgresql+psycopg://"):
        # Let the provider's transaction pooler manage idle connections. Disable
        # connection-local prepared statements for transaction-pooling support.
        connect_args["prepare_threshold"] = None
        options["poolclass"] = NullPool
    return create_engine(url, connect_args=connect_args, pool_pre_ping=True, **options)


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

