"""Markdown ingestion tests."""

import json
import logging
import os
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.init_db import init_db
from app.database.models import Document, DocumentSection
from app.database.session import create_engine_from_url, get_session_factory
from app.ingestion.embeddings import Embedder
from app.ingestion.errors import IngestionError
from app.ingestion.ingest import ingest_documents
from app.ingestion.markdown import parse_markdown

SECRET = "SECRET_LEAVE_BALANCE_42"


def _database_url() -> str:
    configured = os.environ.get("TEST_DATABASE_URL")
    if configured:
        return configured
    url = make_url(get_settings().database_url)
    return url.set(database="knowledge_test").render_as_string(hide_password=False)


def _embedder(
    calls: list[list[str]],
    dimension: int | None = None,
    vector_length: int | None = None,
) -> Embedder:
    size = dimension if dimension is not None else get_settings().embedding_dimension
    width = vector_length if vector_length is not None else size

    def encode(texts: list[str]) -> list[list[float]]:
        calls.append(list(texts))
        return [[0.1] * width for _ in texts]

    return Embedder("sentence-transformers/all-MiniLM-L6-v2", size, encode)


def _write_version(directory: Path, filename: str, body: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / filename).write_text(body, encoding="utf-8")


def _manifest_entry(
    filename: str,
    version: str,
    status: str,
    *,
    document_id: str = "hr-leave-policy",
    title: str = "Leave Policy",
    teams: list[str] | None = None,
) -> dict[str, object]:
    return {
        "document_id": document_id,
        "filename": filename,
        "title": title,
        "allowed_teams": ["HR"] if teams is None else teams,
        "version": version,
        "effective_date": "2026-01-15" if version == "2.0" else "2024-02-01",
        "status": status,
    }


def _write_corpus(root: Path, *, versions: tuple[str, ...] = ("1.0", "2.0")) -> Path:
    v1 = """---
title: Leave Policy
status: superseded by version 2.0
team: hr
---

# Leave Policy

## Annual Leave

Version one grants 10 days.

## Sick Leave

Call the manager.
"""
    v2 = f"""# Leave Policy

## Annual Leave

{SECRET} days are available to full-time staff.

## Sick Leave

Call the manager.
"""
    if "1.0" in versions:
        _write_version(root / "hr", "hr_leave_policy_v1.md", v1)
    if "2.0" in versions:
        _write_version(root / "hr", "hr_leave_policy_v2.md", v2)
    entries = []
    if "1.0" in versions:
        entries.append(_manifest_entry("hr_leave_policy_v1.md", "1.0", "superseded"))
    if "2.0" in versions:
        entries.append(_manifest_entry("hr_leave_policy_v2.md", "2.0", "current"))
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(entries), encoding="utf-8")
    return manifest_path


@pytest.fixture
def db_session() -> Iterator[Session]:
    """Initialize the test database and remove ingested rows afterwards."""
    engine = create_engine_from_url(_database_url())
    init_db(engine)
    session = get_session_factory(engine)()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        cleanup = get_session_factory(engine)()
        try:
            cleanup.execute(delete(DocumentSection))
            cleanup.execute(delete(Document))
            cleanup.commit()
        finally:
            cleanup.close()
            engine.dispose()


def test_heading_hierarchy_skips_front_matter_and_empty_headings() -> None:
    text = """---
status: superseded by version 2.0
---

# Employee Handbook

## Leave Policy

### Eligibility

Full-time employees may request leave.

### Application Process

Submit the form.
"""
    sections = parse_markdown(text, max_chars=1000, overlap_chars=150)

    assert [section.heading_path for section in sections] == [
        "Employee Handbook / Leave Policy / Eligibility",
        "Employee Handbook / Leave Policy / Application Process",
    ]
    assert sections[0].section_heading == "Eligibility"
    assert "superseded by version 2.0" not in sections[0].content
    assert "Full-time employees may request leave." in sections[0].content


def test_code_fence_is_not_split_into_headings() -> None:
    text = """# Runbook

```
# Not a heading
```

Keep this paragraph.
"""
    sections = parse_markdown(text, max_chars=1000, overlap_chars=0)

    assert len(sections) == 1
    assert sections[0].heading_path == "Runbook"
    assert "# Not a heading" in sections[0].content
    assert "Keep this paragraph." in sections[0].content


def test_table_stays_intact_when_longer_than_the_limit() -> None:
    rows = "\n".join(f"| {index} | value |" for index in range(20))
    text = f"# Audit\n\n| Item | Value |\n| --- | --- |\n{rows}\n"
    sections = parse_markdown(text, max_chars=80, overlap_chars=10)

    assert len(sections) == 1
    assert sections[0].content.count("| 19 | value |") == 1
    assert "| Item | Value |" in sections[0].content


def test_large_section_splits_on_blank_lines_with_overlap() -> None:
    text = "# Policy\n\n" + "\n\n".join(["A" * 40, "B" * 40, "C" * 40]) + "\n"
    sections = parse_markdown(text, max_chars=50, overlap_chars=10)

    assert len(sections) == 3
    assert sections[0].part == 1
    assert sections[1].content.startswith("A" * 10)
    assert "B" * 40 in sections[1].content
    assert sections[1].heading_path == "Policy"


def test_missing_file_and_invalid_metadata_are_reported(
    db_session: Session,
    tmp_path: Path,
) -> None:
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            [
                _manifest_entry("missing.md", "1.0", "current"),
                {
                    "document_id": "finance-expense-policy",
                    "filename": "expense.md",
                    "title": "Expenses",
                    "allowed_teams": [],
                    "version": "2.0",
                    "effective_date": "20-01-2026",
                    "status": "published",
                },
            ]
        ),
        encoding="utf-8",
    )
    db_session.add(
        Document(
            document_id="kept-document",
            logical_document_id="kept-document",
            title="Kept",
            filename="kept.md",
            allowed_teams=["HR"],
            confidentiality=None,
            version="1.0",
            effective_date=date(2026, 1, 1),
            status="current",
        )
    )
    db_session.commit()

    with pytest.raises(IngestionError) as caught:
        ingest_documents(
            db_session,
            documents_dir=tmp_path,
            manifest_path=tmp_path / "manifest.json",
            embedder=_embedder([]),
            max_chars=1000,
            overlap_chars=150,
        )

    message = str(caught.value)
    assert "missing.md" in message
    assert "allowed_teams" in message
    assert "effective_date" in message
    assert "status" in message
    assert SECRET not in message
    assert db_session.get(Document, "kept-document") is not None
    assert db_session.get(Document, "hr-leave-policy:1.0") is None


def test_valid_ingestion_assigns_metadata_and_embedding(
    db_session: Session,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    manifest_path = _write_corpus(tmp_path)
    calls: list[list[str]] = []
    with caplog.at_level(logging.INFO):
        summary = ingest_documents(
            db_session,
            documents_dir=tmp_path,
            manifest_path=manifest_path,
            embedder=_embedder(calls),
            max_chars=1000,
            overlap_chars=150,
        )
    db_session.commit()

    assert summary.documents_processed == 1
    assert summary.versions_processed == 2
    assert summary.sections_created == 4
    assert summary.errors == 0
    assert len(calls) == 1
    assert len(calls[0]) == 4
    assert SECRET not in caplog.text
    assert SECRET not in summary.render()

    versions = db_session.scalars(
        select(Document).where(Document.logical_document_id == "hr-leave-policy").order_by(Document.version)
    ).all()
    assert [(row.version, row.status, row.document_id) for row in versions] == [
        ("1.0", "superseded", "hr-leave-policy:1.0"),
        ("2.0", "current", "hr-leave-policy:2.0"),
    ]
    current = db_session.scalars(
        select(DocumentSection)
        .where(DocumentSection.document_id == "hr-leave-policy:2.0")
        .order_by(DocumentSection.section_id)
    ).all()
    annual = next(section for section in current if section.section_heading == "Annual Leave")
    assert annual.heading_path == "Leave Policy / Annual Leave"
    assert annual.section_metadata["logical_document_id"] == "hr-leave-policy"
    assert annual.section_metadata["document_id"] == "hr-leave-policy:2.0"
    assert annual.section_metadata["allowed_teams"] == ["HR"]
    assert annual.section_metadata["confidentiality"] is None
    assert annual.section_metadata["status"] == "current"
    assert annual.section_metadata["filename"] == "hr_leave_policy_v2.md"
    assert annual.section_metadata["effective_date"] == "2026-01-15"
    assert len(annual.embedding) == 384
    assert get_settings().embedding_dimension == 384


def test_wrong_embedding_dimension_is_rejected(db_session: Session, tmp_path: Path) -> None:
    manifest_path = _write_corpus(tmp_path, versions=("2.0",))
    db_session.add(
        Document(
            document_id="kept-document",
            logical_document_id="kept-document",
            title="Kept",
            filename="kept.md",
            allowed_teams=["HR"],
            confidentiality=None,
            version="1.0",
            effective_date=date(2026, 1, 1),
            status="current",
        )
    )
    db_session.commit()

    with pytest.raises(IngestionError, match="Embedding dimension"):
        ingest_documents(
            db_session,
            documents_dir=tmp_path,
            manifest_path=manifest_path,
            embedder=_embedder([], vector_length=2),
            max_chars=1000,
            overlap_chars=150,
        )
    db_session.rollback()

    assert db_session.get(Document, "kept-document") is not None
    assert db_session.get(Document, "hr-leave-policy:2.0") is None


def test_repeated_ingestion_skips_unchanged_and_keeps_superseded_version(
    db_session: Session,
    tmp_path: Path,
) -> None:
    manifest_path = _write_corpus(tmp_path)
    calls: list[list[str]] = []
    ingest_documents(
        db_session,
        documents_dir=tmp_path,
        manifest_path=manifest_path,
        embedder=_embedder(calls),
        max_chars=1000,
        overlap_chars=150,
    )
    db_session.commit()
    calls.clear()

    current_only = tmp_path / "current.json"
    current_only.write_text(
        json.dumps([_manifest_entry("hr_leave_policy_v2.md", "2.0", "current")]),
        encoding="utf-8",
    )
    summary = ingest_documents(
        db_session,
        documents_dir=tmp_path,
        manifest_path=current_only,
        embedder=_embedder(calls),
        max_chars=1000,
        overlap_chars=150,
    )
    db_session.commit()

    assert calls == []
    assert summary.sections_created == 0
    assert summary.sections_unchanged == 2
    superseded = db_session.get(Document, "hr-leave-policy:1.0")
    assert superseded is not None
    assert superseded.status == "superseded"
    superseded_sections = db_session.scalars(
        select(DocumentSection).where(DocumentSection.document_id == "hr-leave-policy:1.0")
    ).all()
    assert len(superseded_sections) == 2

    updated = (tmp_path / "hr" / "hr_leave_policy_v2.md").read_text(encoding="utf-8")
    (tmp_path / "hr" / "hr_leave_policy_v2.md").write_text(
        updated.replace("full-time staff", "part-time staff"),
        encoding="utf-8",
    )
    calls.clear()
    summary = ingest_documents(
        db_session,
        documents_dir=tmp_path,
        manifest_path=current_only,
        embedder=_embedder(calls),
        max_chars=1000,
        overlap_chars=150,
    )
    db_session.commit()

    assert summary.sections_updated == 1
    assert summary.sections_unchanged == 1
    assert len(calls) == 1
    assert len(calls[0]) == 1
    assert "part-time staff" in calls[0][0]
    stored = db_session.scalars(select(Document.document_id)).all()
    assert stored.count("hr-leave-policy:1.0") == 1
    assert stored.count("hr-leave-policy:2.0") == 1
