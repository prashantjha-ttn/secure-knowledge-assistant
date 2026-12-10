"""HTTP request and response models."""

from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    """Question from an authenticated caller. Team is not accepted here."""

    question: str

    @field_validator("question")
    @classmethod
    def question_not_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("question must not be empty")
        return cleaned


class CitationResponse(BaseModel):
    """Citation fields from the LangGraph workflow."""

    document_id: str
    document_title: str
    version: str
    section: str


class AskResponse(BaseModel):
    """Answer returned by POST /ask."""

    answer: str
    citations: list[CitationResponse]
    refused: bool


class ErrorResponse(BaseModel):
    """Generic error payload that does not leak internals."""

    detail: str


class HealthResponse(BaseModel):
    """Health check payload."""

    status: str = Field(examples=["ok"])
