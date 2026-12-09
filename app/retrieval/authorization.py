"""SQL filters applied before any document content is loaded."""

from sqlalchemy import ColumnElement, and_, or_

from app.auth.context import AuthContext
from app.database.models import Document

CONFIDENTIALITY_FOR_TEAM = {
    "HR": "HR only",
    "FINANCE": "Finance only",
}

NOT_FOUND_MESSAGE = "The requested information was not found."


def authorized_document_clause(
    auth: AuthContext,
    *,
    include_historical: bool = False,
) -> ColumnElement[bool]:
    """Restrict rows to the authenticated team's current, allowed documents."""
    confidentiality = CONFIDENTIALITY_FOR_TEAM.get(auth.team)
    if confidentiality is None:
        confidentiality_clause = Document.confidentiality.is_(None)
    else:
        confidentiality_clause = or_(
            Document.confidentiality.is_(None),
            Document.confidentiality == confidentiality,
        )
    clauses: list[ColumnElement[bool]] = [
        Document.allowed_teams.contains([auth.team]),
        confidentiality_clause,
    ]
    if not include_historical:
        clauses.append(Document.status == "current")
    return and_(*clauses)
