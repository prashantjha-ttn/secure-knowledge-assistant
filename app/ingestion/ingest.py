"""Load Markdown documents into PostgreSQL."""

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.models import Document, DocumentSection
from app.database.session import session_scope
from app.ingestion.embeddings import Embedder
from app.ingestion.errors import IngestionError
from app.ingestion.manifest import ManifestDocument, load_manifest
from app.ingestion.markdown import ParsedSection, parse_markdown

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class IngestSummary:
    """Counts from one ingestion run."""

    documents_processed: int
    versions_processed: int
    sections_created: int
    sections_updated: int
    sections_unchanged: int
    sections_removed: int
    errors: int

    def render(self) -> str:
        """Return a count summary without document content."""
        return "\n".join(
            [
                f"Documents processed: {self.documents_processed}",
                f"Versions processed: {self.versions_processed}",
                f"Sections created: {self.sections_created}",
                f"Sections updated: {self.sections_updated}",
                f"Sections unchanged: {self.sections_unchanged}",
                f"Sections removed: {self.sections_removed}",
                f"Errors encountered: {self.errors}",
            ]
        )


@dataclass
class _PendingSection:
    document: ManifestDocument
    section_id: str
    parsed: ParsedSection
    content_hash: str
    existing: DocumentSection | None


def ingest_documents(
    session: Session,
    *,
    documents_dir: Path,
    manifest_path: Path,
    embedder: Embedder,
    max_chars: int,
    overlap_chars: int,
) -> IngestSummary:
    """Validate the manifest, then upsert versions and changed sections."""
    documents = load_manifest(manifest_path, documents_dir)
    prepared = [_prepare(document, max_chars, overlap_chars) for document in documents]
    for document, _sections in prepared:
        _upsert_document(session, document)
    session.flush()

    created = 0
    updated = 0
    unchanged = 0
    removed = 0
    pending: list[_PendingSection] = []
    for document, sections in prepared:
        existing = {
            row.section_id: row
            for row in session.scalars(
                select(DocumentSection).where(
                    DocumentSection.document_id == document.version_document_id
                )
            )
        }
        section_ids = _section_ids(document.version_document_id, sections)
        seen: set[str] = set()
        for section_id, parsed in zip(section_ids, sections, strict=True):
            seen.add(section_id)
            digest = _content_hash(parsed.content)
            current = existing.get(section_id)
            stored_hash = ""
            if current is not None:
                stored = current.section_metadata.get("content_sha256")
                stored_hash = stored if isinstance(stored, str) else ""
            if current is not None and stored_hash == digest:
                current.section_heading = parsed.section_heading
                current.heading_path = parsed.heading_path
                current.section_metadata = _section_metadata(document, parsed, digest)
                unchanged += 1
                continue
            pending.append(
                _PendingSection(document, section_id, parsed, digest, current)
            )
        for section_id, row in existing.items():
            if section_id not in seen:
                session.delete(row)
                removed += 1

    vectors = embedder.embed([item.parsed.content for item in pending])
    for item, vector in zip(pending, vectors, strict=True):
        metadata = _section_metadata(item.document, item.parsed, item.content_hash)
        if item.existing is None:
            session.add(
                DocumentSection(
                    section_id=item.section_id,
                    document_id=item.document.version_document_id,
                    section_heading=item.parsed.section_heading,
                    heading_path=item.parsed.heading_path,
                    content=item.parsed.content,
                    embedding=vector,
                    section_metadata=metadata,
                )
            )
            created += 1
            continue
        item.existing.section_heading = item.parsed.section_heading
        item.existing.heading_path = item.parsed.heading_path
        item.existing.content = item.parsed.content
        item.existing.embedding = vector
        item.existing.section_metadata = metadata
        updated += 1

    summary = IngestSummary(
        documents_processed=len({document.logical_document_id for document, _ in prepared}),
        versions_processed=len(prepared),
        sections_created=created,
        sections_updated=updated,
        sections_unchanged=unchanged,
        sections_removed=removed,
        errors=0,
    )
    logger.info(
        "Ingestion finished documents=%s versions=%s created=%s updated=%s "
        "unchanged=%s removed=%s errors=%s",
        summary.documents_processed,
        summary.versions_processed,
        summary.sections_created,
        summary.sections_updated,
        summary.sections_unchanged,
        summary.sections_removed,
        summary.errors,
    )
    return summary


def _prepare(
    document: ManifestDocument,
    max_chars: int,
    overlap_chars: int,
) -> tuple[ManifestDocument, list[ParsedSection]]:
    try:
        text = document.path.read_text(encoding="utf-8")
    except UnicodeError:
        raise IngestionError([f"{document.filename} is not valid UTF-8."]) from None
    return document, parse_markdown(text, max_chars=max_chars, overlap_chars=overlap_chars)


def _upsert_document(session: Session, document: ManifestDocument) -> None:
    row = session.get(Document, document.version_document_id)
    if row is None:
        session.add(
            Document(
                document_id=document.version_document_id,
                logical_document_id=document.logical_document_id,
                title=document.title,
                filename=document.filename,
                allowed_teams=list(document.allowed_teams),
                confidentiality=document.confidentiality,
                version=document.version,
                effective_date=document.effective_date,
                status=document.status,
            )
        )
        return
    row.logical_document_id = document.logical_document_id
    row.title = document.title
    row.filename = document.filename
    row.allowed_teams = list(document.allowed_teams)
    row.confidentiality = document.confidentiality
    row.version = document.version
    row.effective_date = document.effective_date
    row.status = document.status


def _section_ids(version_document_id: str, sections: list[ParsedSection]) -> list[str]:
    seen: dict[str, int] = {}
    identifiers: list[str] = []
    for section in sections:
        part = "" if section.part is None else f":part-{section.part}"
        key = f"{section.heading_path}{part}"
        seen[key] = seen.get(key, 0) + 1
        duplicate = f":{seen[key]}" if seen[key] > 1 else ""
        identifiers.append(f"{version_document_id}:{key}{duplicate}")
    return identifiers


def _content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _section_metadata(
    document: ManifestDocument,
    parsed: ParsedSection,
    content_hash: str,
) -> dict[str, object]:
    return {
        "document_id": document.version_document_id,
        "logical_document_id": document.logical_document_id,
        "title": document.title,
        "allowed_teams": list(document.allowed_teams),
        "confidentiality": document.confidentiality,
        "version": document.version,
        "effective_date": document.effective_date.isoformat(),
        "status": document.status,
        "section_heading": parsed.section_heading,
        "heading_path": parsed.heading_path,
        "filename": document.filename,
        "content_sha256": content_hash,
    }


def main() -> None:
    """Ingest every document listed in the manifest."""
    settings = get_settings()
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    documents_dir = Path(settings.documents_dir)
    embedder = Embedder(settings.embedding_model, settings.embedding_dimension)
    try:
        with session_scope() as session:
            summary = ingest_documents(
                session,
                documents_dir=documents_dir,
                manifest_path=documents_dir / "manifest.json",
                embedder=embedder,
                max_chars=settings.section_max_chars,
                overlap_chars=settings.section_overlap_chars,
            )
    except IngestionError as exc:
        logger.error("Ingestion failed: %s", "; ".join(exc.messages))
        raise SystemExit(1) from None
    print(summary.render())


if __name__ == "__main__":
    main()
