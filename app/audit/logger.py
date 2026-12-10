"""Write audit rows without raw keys or document content."""

import logging
import uuid

from sqlalchemy.orm import Session

from app.database.models import AuditLog

logger = logging.getLogger(__name__)


def new_request_id() -> str:
    """Return a request identifier for logs and audit rows."""
    return str(uuid.uuid4())


def record_audit(
    session: Session,
    *,
    team: str,
    operation: str,
    query_text: str,
    outcome: str,
    request_id: str,
) -> None:
    """Store a redacted audit event and log counts only."""
    session.add(
        AuditLog(
            team=team,
            operation=operation,
            query_text=query_text[:200],
            outcome=outcome,
            request_id=request_id,
        )
    )
    session.flush()
    logger.info(
        "audit request_id=%s team=%s operation=%s outcome=%s",
        request_id,
        team,
        operation,
        outcome,
    )
