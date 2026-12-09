"""Typed LangGraph state for the knowledge assistant."""

from dataclasses import dataclass
from typing import Annotated, TypedDict

from app.auth.context import AuthContext
from app.retrieval.search import SearchResult

REFUSAL_MESSAGE = "I don't know based on the available documents."
HISTORICAL_PHRASES = (
    "previous version",
    "old policy",
    "old leave",
    "superseded",
    "historical",
    "used to",
)


@dataclass(frozen=True)
class Citation:
    """A citation that must match a retrieved section."""

    document_id: str
    title: str
    version: str
    section_heading: str
    heading_path: str


@dataclass(frozen=True)
class AgentResult:
    """Structured graph output."""

    answer: str
    citations: list[Citation]
    refused: bool
    sources: list[SearchResult]


def keep_auth(current: AuthContext | None, incoming: AuthContext | None) -> AuthContext:
    """Keep the trusted team. Ignore later attempts to replace it."""
    if current is not None:
        return current
    if incoming is None:
        raise ValueError("AuthContext is required.")
    return incoming


class AgentState(TypedDict):
    """Question-answering state. The LLM does not own the team field."""

    question: str
    rewritten_question: str | None
    auth: Annotated[AuthContext, keep_auth]
    include_historical: bool
    retrieved: list[SearchResult]
    relevant: bool
    rewrite_count: int
    answer: str
    citations: list[Citation]
    refused: bool
