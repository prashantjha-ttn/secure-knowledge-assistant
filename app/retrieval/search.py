"""Hybrid retrieval over authorized document sections."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, joinedload

from app.auth.context import AuthContext
from app.database.models import Document, DocumentSection
from app.ingestion.embeddings import Embedder
from app.retrieval.authorization import authorized_document_clause
from app.retrieval.bm25 import bm25_scores


@dataclass(frozen=True)
class SearchResult:
    """One authorized section returned for answering and citation."""

    document_id: str
    logical_document_id: str
    title: str
    version: str
    effective_date: date
    section_heading: str
    heading_path: str
    content: str
    score: float
    filename: str
    section_id: str


def authorized_section_query(
    auth: AuthContext,
    *,
    include_historical: bool = False,
) -> Select[tuple[DocumentSection]]:
    """Select sections only after team, confidentiality, and status filters."""
    return (
        select(DocumentSection)
        .join(Document, DocumentSection.document_id == Document.document_id)
        .options(joinedload(DocumentSection.document))
        .where(authorized_document_clause(auth, include_historical=include_historical))
    )


def search_sections(
    session: Session,
    auth: AuthContext,
    query: str,
    embedder: Embedder,
    *,
    top_k: int,
    candidate_k: int,
    vector_weight: float,
    include_historical: bool = False,
) -> list[SearchResult]:
    """Rank authorized sections with cosine similarity and BM25."""
    query_vector = embedder.embed([query])[0]
    distance = DocumentSection.embedding.cosine_distance(query_vector)
    access = authorized_document_clause(auth, include_historical=include_historical)
    candidates = session.scalars(
        authorized_section_query(auth, include_historical=include_historical)
        .order_by(distance)
        .limit(max(candidate_k, top_k))
    ).unique().all()
    if not candidates:
        return []
    distances = {
        section_id: float(value)
        for section_id, value in session.execute(
            select(DocumentSection.section_id, distance)
            .join(Document, DocumentSection.document_id == Document.document_id)
            .where(
                access,
                DocumentSection.section_id.in_([row.section_id for row in candidates]),
            )
        )
    }
    vector_raw = [
        1.0 - min(distances.get(row.section_id, 2.0) / 2.0, 1.0) for row in candidates
    ]
    keyword_raw = bm25_scores(query, [row.content for row in candidates])
    combined = _combine(vector_raw, keyword_raw, vector_weight)
    ranked = sorted(
        zip(candidates, combined, strict=True),
        key=lambda item: item[1],
        reverse=True,
    )
    return [to_search_result(section, score) for section, score in ranked[:top_k]]


def _combine(
    vector_scores: list[float],
    keyword_scores: list[float],
    vector_weight: float,
) -> list[float]:
    vector_norm = _minmax(vector_scores)
    keyword_norm = _minmax(keyword_scores)
    keyword_weight = 1.0 - vector_weight
    return [
        vector_weight * vector + keyword_weight * keyword
        for vector, keyword in zip(vector_norm, keyword_norm, strict=True)
    ]


def _minmax(scores: list[float]) -> list[float]:
    lowest = min(scores)
    highest = max(scores)
    if highest == lowest:
        return [1.0 if highest > 0 else 0.0 for _ in scores]
    return [(score - lowest) / (highest - lowest) for score in scores]


def to_search_result(section: DocumentSection, score: float) -> SearchResult:
    document = section.document
    return SearchResult(
        document_id=document.document_id,
        logical_document_id=document.logical_document_id,
        title=document.title,
        version=document.version,
        effective_date=document.effective_date,
        section_heading=section.section_heading,
        heading_path=section.heading_path,
        content=section.content,
        score=score,
        filename=document.filename,
        section_id=section.section_id,
    )
