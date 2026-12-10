"""MCP tool implementations over the shared knowledge service."""

from sqlalchemy.orm import Session

from app.audit.logger import new_request_id, record_audit
from app.auth.context import AuthContext
from app.retrieval.authorization import NOT_FOUND_MESSAGE
from app.retrieval.search import SearchResult
from app.services.knowledge import KnowledgeService, SourceRecord


def search_knowledge(
    session: Session,
    knowledge: KnowledgeService,
    auth: AuthContext,
    query: str,
    top_k: int | None = None,
    include_historical: bool = False,
) -> dict[str, object]:
    """Search authorized sections. Team is never a tool argument."""
    request_id = new_request_id()
    results = knowledge.search(
        session,
        auth,
        query,
        top_k=top_k,
        include_historical=include_historical,
    )
    record_audit(
        session,
        team=auth.team,
        operation="search_knowledge",
        query_text=query,
        outcome="hits" if results else "not_found",
        request_id=request_id,
    )
    return {
        "results": [_section_payload(result) for result in results],
        "request_id": request_id,
    }


def get_document_section(
    session: Session,
    knowledge: KnowledgeService,
    auth: AuthContext,
    document_id: str,
    section_id: str | None = None,
    section_heading: str | None = None,
    include_historical: bool = False,
) -> dict[str, object]:
    """Return one authorized section, or the generic not-found payload."""
    request_id = new_request_id()
    lookup = knowledge.get_section(
        session,
        auth,
        document_id,
        section_id=section_id,
        section_heading=section_heading,
        include_historical=include_historical,
    )
    record_audit(
        session,
        team=auth.team,
        operation="get_document_section",
        query_text=document_id,
        outcome="found" if lookup.found else "not_found",
        request_id=request_id,
    )
    if not lookup.found or lookup.result is None:
        return {"found": False, "message": NOT_FOUND_MESSAGE, "request_id": request_id}
    return {
        "found": True,
        "message": None,
        "section": _section_payload(lookup.result),
        "request_id": request_id,
    }


def list_sources(
    session: Session,
    knowledge: KnowledgeService,
    auth: AuthContext,
    include_historical: bool = False,
) -> dict[str, object]:
    """List documents the authenticated team may see."""
    request_id = new_request_id()
    sources = knowledge.list_sources(
        session, auth, include_historical=include_historical
    )
    record_audit(
        session,
        team=auth.team,
        operation="list_sources",
        query_text="",
        outcome="ok",
        request_id=request_id,
    )
    return {
        "sources": [_source_payload(source) for source in sources],
        "request_id": request_id,
    }


def _section_payload(result: SearchResult) -> dict[str, object]:
    return {
        "document_id": result.document_id,
        "logical_document_id": result.logical_document_id,
        "title": result.title,
        "version": result.version,
        "effective_date": result.effective_date.isoformat(),
        "section_heading": result.section_heading,
        "heading_path": result.heading_path,
        "content": result.content,
        "score": result.score,
        "filename": result.filename,
        "section_id": result.section_id,
    }


def _source_payload(source: SourceRecord) -> dict[str, object]:
    return {
        "document_id": source.document_id,
        "logical_document_id": source.logical_document_id,
        "title": source.title,
        "version": source.version,
        "effective_date": source.effective_date.isoformat(),
        "status": source.status,
        "filename": source.filename,
        "section_headings": list(source.section_headings),
    }
