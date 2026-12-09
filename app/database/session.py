"""Database engine, sessions, and connection checks."""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings


class DatabaseConnectionError(Exception):
    """Raised when PostgreSQL cannot be reached."""


def create_engine_from_url(database_url: str) -> Engine:
    """Create an engine for a PostgreSQL URL."""
    return create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 5},
    )


def get_engine() -> Engine:
    """Create an engine from the configured database URL."""
    return create_engine_from_url(get_settings().database_url)


def get_session_factory(engine: Engine | None = None) -> sessionmaker[Session]:
    """Return a session factory bound to the given or configured engine."""
    return sessionmaker(
        bind=engine or get_engine(),
        autoflush=False,
        expire_on_commit=False,
    )


def check_connection(engine: Engine) -> None:
    """Verify that the database accepts a connection.

    The raised message does not include the database URL or password.
    """
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except OperationalError as exc:
        raise DatabaseConnectionError(
            "Cannot connect to PostgreSQL. Check that the database is running "
            "and DATABASE_URL is set."
        ) from exc


@contextmanager
def session_scope(engine: Engine | None = None) -> Iterator[Session]:
    """Provide a session that commits on success and rolls back on error."""
    session = get_session_factory(engine)()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
