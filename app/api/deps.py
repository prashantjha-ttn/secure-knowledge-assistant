"""FastAPI dependencies for sessions, auth, and shared services."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.context import AuthContext
from app.auth.keys import AuthenticationError, authenticate_api_key
from app.config import get_settings
from app.database.session import DatabaseConnectionError, get_session_factory
from app.ingestion.embeddings import Embedder
from app.services.knowledge import KnowledgeService

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Invalid API key.",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_db() -> Iterator[Session]:
    """Yield a database session for one request."""
    try:
        session = get_session_factory()()
    except DatabaseConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The service is temporarily unavailable.",
        ) from exc
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_auth_context(
    session: Annotated[Session, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> AuthContext:
    """Resolve the caller team from the Authorization Bearer API key."""
    if authorization is None or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    raw_key = authorization.removeprefix("Bearer ").strip()
    if not raw_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        return authenticate_api_key(session, raw_key)
    except AuthenticationError as exc:
        raise _UNAUTHORIZED from exc


@lru_cache(maxsize=1)
def get_knowledge_service() -> KnowledgeService:
    """Return the shared knowledge service used by the API."""
    settings = get_settings()
    embedder = Embedder(settings.embedding_model, settings.embedding_dimension)
    return KnowledgeService(embedder, settings)
