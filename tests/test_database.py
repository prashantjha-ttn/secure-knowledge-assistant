"""Database schema tests against an isolated PostgreSQL database."""

import os
from collections.abc import Iterator
from datetime import date

import pytest
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.init_db import init_db
from app.database.models import ApiKey, AuditLog, Document, DocumentSection
from app.database.session import (
    DatabaseConnectionError,
    check_connection,
    create_engine_from_url,
    get_session_factory,
)


def _database_url() -> str:
    """Return the isolated test database URL."""
    configured = os.environ.get("TEST_DATABASE_URL")
    if configured:
        return configured
    url = make_url(get_settings().database_url)
    return url.set(database="knowledge_test").render_as_string(hide_password=False)


def _embedding() -> list[float]:
    return [0.0] * get_settings().embedding_dimension


def _document(
    document_id: str,
    logical_document_id: str,
    version: str,
    filename: str,
    allowed_teams: list[str],
    status: str,
    confidentiality: str | None = None,
) -> Document:
    return Document(
        document_id=document_id,
        logical_document_id=logical_document_id,
        title="Leave Policy",
        filename=filename,
        allowed_teams=allowed_teams,
        confidentiality=confidentiality,
        version=version,
        effective_date=date(2026, 1, 1),
        status=status,
    )


@pytest.fixture
def db_session() -> Iterator[Session]:
    """Initialize the test database and remove rows after each test."""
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
            cleanup.execute(delete(AuditLog))
            cleanup.execute(delete(ApiKey))
            cleanup.execute(delete(Document))
            cleanup.commit()
        finally:
            cleanup.close()
            engine.dispose()


def test_settings_expose_database_configuration() -> None:
    settings = get_settings()

    assert settings.database_url.startswith("postgresql")
    assert settings.embedding_dimension == 384
    assert DocumentSection.__table__.c.embedding.type.dim == 384


def test_connection_failure_omits_database_url() -> None:
    secret = "super-secret-password"
    engine = create_engine_from_url(
        f"postgresql+psycopg://knowledge:{secret}@127.0.0.1:1/knowledge"
    )

    with pytest.raises(DatabaseConnectionError) as caught:
        check_connection(engine)

    message = str(caught.value)
    assert "Cannot connect to PostgreSQL" in message
    assert secret not in message
    assert "127.0.0.1" not in message
    engine.dispose()


def test_document_versions_share_logical_id_and_stay_unique(db_session: Session) -> None:
    db_session.add(
        _document(
            "hr-leave-policy:1.0",
            "hr-leave-policy",
            "1.0",
            "hr_leave_policy_v1.md",
            ["HR"],
            "superseded",
        )
    )
    db_session.add(
        _document(
            "hr-leave-policy:2.0",
            "hr-leave-policy",
            "2.0",
            "hr_leave_policy_v2.md",
            ["HR"],
            "current",
        )
    )
    db_session.commit()

    stored = db_session.scalars(
        select(Document)
        .where(Document.logical_document_id == "hr-leave-policy")
        .order_by(Document.version)
    ).all()
    assert [document.version for document in stored] == ["1.0", "2.0"]
    assert {document.document_id for document in stored} == {
        "hr-leave-policy:1.0",
        "hr-leave-policy:2.0",
    }

    db_session.add(
        _document(
            "hr-leave-policy:2.0-duplicate",
            "hr-leave-policy",
            "2.0",
            "hr_leave_policy_v2_copy.md",
            ["HR"],
            "current",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
    db_session.expunge_all()

    db_session.add(
        _document(
            "hr-leave-policy:2.0",
            "hr-leave-policy",
            "3.0",
            "hr_leave_policy_v3.md",
            ["HR"],
            "current",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_section_belongs_to_document(db_session: Session) -> None:
    db_session.add(
        DocumentSection(
            section_id="missing-section",
            document_id="missing-document",
            section_heading="Eligibility",
            heading_path="Leave Policy / Eligibility",
            content="Employees may request leave.",
            embedding=_embedding(),
            section_metadata={"filename": "hr_leave_policy_v2.md"},
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    document = _document(
        "hr-leave-policy:2.0",
        "hr-leave-policy",
        "2.0",
        "hr_leave_policy_v2.md",
        ["HR"],
        "current",
    )
    document.sections.append(
        DocumentSection(
            section_id="leave-eligibility",
            document_id="hr-leave-policy:2.0",
            section_heading="Eligibility",
            heading_path="Leave Policy / Eligibility",
            content="Employees may request leave.",
            embedding=_embedding(),
            section_metadata={"filename": "hr_leave_policy_v2.md"},
        )
    )
    db_session.add(document)
    db_session.commit()

    stored = db_session.get(Document, "hr-leave-policy:2.0")
    assert stored is not None
    assert stored.sections[0].section_id == "leave-eligibility"
    assert stored.sections[0].document.document_id == "hr-leave-policy:2.0"
    assert len(stored.sections[0].embedding) == 384


def test_api_key_stores_hash_only(db_session: Session) -> None:
    column_names = set(ApiKey.__table__.columns.keys())
    assert "key_hash" in column_names
    assert "api_key" not in column_names
    assert "raw_key" not in column_names

    db_session.add(
        ApiKey(
            key_id="key-hr",
            key_hash="hash-hr-demo",
            team="HR",
            status="active",
        )
    )
    db_session.commit()

    stored = db_session.get(ApiKey, "key-hr")
    assert stored is not None
    assert stored.key_hash == "hash-hr-demo"
    assert stored.revoked_at is None

    db_session.add(
        ApiKey(
            key_id="key-hr-copy",
            key_hash="hash-hr-demo",
            team="HR",
            status="revoked",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_audit_log_creation(db_session: Session) -> None:
    db_session.add(
        AuditLog(
            team="HR",
            operation="search_knowledge",
            query_text="[redacted question]",
            outcome="answered",
            request_id="request-1",
        )
    )
    db_session.commit()

    stored = db_session.scalars(select(AuditLog)).one()
    assert stored.team == "HR"
    assert stored.operation == "search_knowledge"
    assert stored.query_text == "[redacted question]"
    assert stored.outcome == "answered"
    assert stored.request_id == "request-1"
    assert stored.timestamp is not None
    assert "key_hash" not in AuditLog.__table__.columns
    assert "content" not in AuditLog.__table__.columns


def test_team_and_status_filter(db_session: Session) -> None:
    db_session.add_all(
        [
            _document(
                "all-code-of-conduct:3.0",
                "all-code-of-conduct",
                "3.0",
                "all_code_of_conduct.md",
                ["HR", "FINANCE", "ENGINEERING"],
                "current",
            ),
            _document(
                "hr-leave-policy:1.0",
                "hr-leave-policy",
                "1.0",
                "hr_leave_policy_v1.md",
                ["HR"],
                "superseded",
            ),
            _document(
                "hr-leave-policy:2.0",
                "hr-leave-policy",
                "2.0",
                "hr_leave_policy_v2.md",
                ["HR"],
                "current",
            ),
            _document(
                "finance-expense-policy:2.0",
                "finance-expense-policy",
                "2.0",
                "finance_expense_policy.md",
                ["FINANCE"],
                "current",
                "Finance only",
            ),
        ]
    )
    db_session.commit()

    visible = db_session.scalars(
        select(Document)
        .where(
            Document.status == "current",
            Document.allowed_teams.contains(["HR"]),
        )
        .order_by(Document.document_id)
    ).all()

    assert [document.document_id for document in visible] == [
        "all-code-of-conduct:3.0",
        "hr-leave-policy:2.0",
    ]
