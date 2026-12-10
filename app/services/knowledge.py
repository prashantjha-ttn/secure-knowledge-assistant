"""Shared knowledge operations used by the API and MCP."""

import logging
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.context import AuthContext
from app.config import Settings, get_settings
from app.database.models import Document, DocumentSection
from app.ingestion.embeddings import Embedder
from app.retrieval.authorization import NOT_FOUND_MESSAGE, authorized_document_clause
from app.retrieval.search import (
    SearchResult,
    authorized_section_query,
    search_sections,
    to_search_result,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SourceRecord:
    """An authorized document that may be cited later."""

    document_id: str
    logical_document_id: str
    title: str
    version: str
    status: str
    filename: str
    effective_date: date
    section_headings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class SectionLookup:
    """A section lookup that does not distinguish missing from unauthorized."""

    found: bool
    message: str | None = None
    result: SearchResult | None = None


class KnowledgeService:
    """Retrieve authorized sections. Team identity comes only from AuthContext."""

    def __init__(self, embedder: Embedder, settings: Settings | None = None) -> None:
        self._embedder = embedder
        self._settings = settings or get_settings()

    def search(
        self,
        session: Session,
        auth: AuthContext,
        query: str,
        *,
        top_k: int | None = None,
        include_historical: bool = False,
    ) -> list[SearchResult]:
        """Return ranked sections the authenticated team may read."""
        results = search_sections(
            session,
            auth,
            query,
            self._embedder,
            top_k=top_k or self._settings.retrieval_top_k,
            candidate_k=self._settings.retrieval_candidate_k,
            vector_weight=self._settings.retrieval_vector_weight,
            include_historical=include_historical,
        )
        logger.info(
            "search team=%s historical=%s hits=%s",
            auth.team,
            include_historical,
            len(results),
        )
        return results

    def get_section(
        self,
        session: Session,
        auth: AuthContext,
        document_id: str,
        section_id: str | None = None,
        section_heading: str | None = None,
        *,
        include_historical: bool = False,
    ) -> SectionLookup:
        """Return one authorized section, or the generic not-found result."""
        statement = authorized_section_query(
            auth, include_historical=include_historical
        ).where(DocumentSection.document_id == document_id)
        if section_id is not None:
            statement = statement.where(DocumentSection.section_id == section_id)
        elif section_heading is not None:
            statement = statement.where(DocumentSection.section_heading == section_heading)
        section = session.scalars(statement).unique().first()
        if section is None:
            logger.info(
                "get_section team=%s outcome=not_found",
                auth.team,
            )
            return SectionLookup(found=False, message=NOT_FOUND_MESSAGE)
        logger.info("get_section team=%s outcome=found", auth.team)
        return SectionLookup(found=True, result=to_search_result(section, 1.0))

    def list_sources(
        self,
        session: Session,
        auth: AuthContext,
        *,
        include_historical: bool = False,
    ) -> list[SourceRecord]:
        """Return authorized documents, never restricted titles."""
        documents = session.scalars(
            select(Document)
            .where(authorized_document_clause(auth, include_historical=include_historical))
            .order_by(Document.title, Document.version)
        ).all()
        headings_by_document: dict[str, list[str]] = {}
        if documents:
            rows = session.execute(
                select(DocumentSection.document_id, DocumentSection.section_heading)
                .join(Document, DocumentSection.document_id == Document.document_id)
                .where(
                    authorized_document_clause(auth, include_historical=include_historical),
                    DocumentSection.document_id.in_(
                        [document.document_id for document in documents]
                    ),
                )
                .order_by(DocumentSection.heading_path)
            ).all()
            for document_id, heading in rows:
                headings_by_document.setdefault(document_id, []).append(heading)
        logger.info("list_sources team=%s count=%s", auth.team, len(documents))
        return [
            SourceRecord(
                document_id=document.document_id,
                logical_document_id=document.logical_document_id,
                title=document.title,
                version=document.version,
                status=document.status,
                filename=document.filename,
                effective_date=document.effective_date,
                section_headings=headings_by_document.get(document.document_id, []),
            )
            for document in documents
        ]
