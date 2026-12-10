"""POST /ask using the LangGraph workflow."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.agent.graph import ask as run_agent
from app.agent.llm import AgentLLM
from app.agent.state import AgentResult
from app.api.deps import get_auth_context, get_db, get_knowledge_service
from app.api.schemas import AskRequest, AskResponse, CitationResponse
from app.audit.logger import new_request_id, record_audit
from app.auth.context import AuthContext
from app.database.session import DatabaseConnectionError
from app.services.knowledge import KnowledgeService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["ask"])


def get_llm() -> AgentLLM | None:
    """Use the configured Ollama client unless tests override this dependency."""
    return None


@router.post("/ask", response_model=AskResponse)
def ask_question(
    payload: AskRequest,
    request: Request,
    session: Annotated[Session, Depends(get_db)],
    auth: Annotated[AuthContext, Depends(get_auth_context)],
    knowledge: Annotated[KnowledgeService, Depends(get_knowledge_service)],
    llm: Annotated[AgentLLM | None, Depends(get_llm)],
) -> AskResponse:
    """Answer a question for the team bound to the API key."""
    request_id = new_request_id()
    request.state.request_id = request_id
    request.state.team = auth.team
    try:
        result = run_agent(session, knowledge, auth, payload.question, llm=llm)
    except DatabaseConnectionError as exc:
        record_audit(
            session,
            team=auth.team,
            operation="POST /ask",
            query_text=payload.question,
            outcome="database_unavailable",
            request_id=request_id,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The service is temporarily unavailable.",
        ) from exc
    except Exception as exc:
        if _is_llm_failure(exc):
            record_audit(
                session,
                team=auth.team,
                operation="POST /ask",
                query_text=payload.question,
                outcome="llm_unavailable",
                request_id=request_id,
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The language model is temporarily unavailable.",
            ) from exc
        logger.exception("ask failed request_id=%s team=%s", request_id, auth.team)
        record_audit(
            session,
            team=auth.team,
            operation="POST /ask",
            query_text=payload.question,
            outcome="error",
            request_id=request_id,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The request could not be completed.",
        ) from exc
    record_audit(
        session,
        team=auth.team,
        operation="POST /ask",
        query_text=payload.question,
        outcome="refused" if result.refused else "answered",
        request_id=request_id,
    )
    return _to_response(result)


def _to_response(result: AgentResult) -> AskResponse:
    return AskResponse(
        answer=result.answer,
        refused=result.refused,
        citations=[
            CitationResponse(
                document_id=citation.document_id,
                document_title=citation.title,
                version=citation.version,
                section=citation.heading_path,
            )
            for citation in result.citations
        ],
    )


def _is_llm_failure(exc: Exception) -> bool:
    name = type(exc).__name__.lower()
    message = str(exc).lower()
    return "ollama" in message or "connect" in name or "connect" in message
