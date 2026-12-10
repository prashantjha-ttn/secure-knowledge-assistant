"""Hash and look up API keys. Raw keys are never stored."""

import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.context import AuthContext
from app.database.models import ApiKey


class AuthenticationError(Exception):
    """Raised when the caller is not authenticated."""


def hash_api_key(raw_key: str) -> str:
    """Return the SHA-256 hex digest of an API key."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def authenticate_api_key(session: Session, raw_key: str) -> AuthContext:
    """Resolve a presented key to a trusted team, or raise AuthenticationError."""
    key_hash = hash_api_key(raw_key)
    record = session.scalars(select(ApiKey).where(ApiKey.key_hash == key_hash)).first()
    if record is None or record.status != "active":
        raise AuthenticationError("Invalid API key.")
    return AuthContext(team=record.team)
