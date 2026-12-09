"""Trusted team identity for retrieval."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AuthContext:
    """Team resolved by the backend. Retrieval never reads a team from a query."""

    team: str
