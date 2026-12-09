"""Create the pgvector extension and application tables."""

from sqlalchemy import Engine, text
from sqlalchemy.exc import ProgrammingError

from app.database.models import Base
from app.database.session import check_connection, get_engine


def _vector_extension_installed(engine: Engine) -> bool:
    with engine.connect() as connection:
        installed = connection.execute(
            text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        ).scalar()
    return installed == 1


def _ensure_pgvector(engine: Engine) -> None:
    """Create pgvector, or continue when an administrator already installed it."""
    privilege_error: ProgrammingError | None = None
    with engine.connect() as connection:
        try:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            connection.commit()
            return
        except ProgrammingError as exc:
            connection.rollback()
            if "permission denied to create extension" not in str(exc).lower():
                raise
            privilege_error = exc
    if not _vector_extension_installed(engine):
        raise RuntimeError(
            "The pgvector extension is not installed. A database administrator "
            "must run CREATE EXTENSION vector before initialization."
        ) from privilege_error


def init_db(engine: Engine | None = None) -> None:
    """Enable pgvector and create tables in the configured database."""
    database_engine = engine or get_engine()
    check_connection(database_engine)
    _ensure_pgvector(database_engine)
    Base.metadata.create_all(database_engine)


def main() -> None:
    """Initialize the database named by DATABASE_URL."""
    init_db()


if __name__ == "__main__":
    main()
