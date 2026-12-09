"""Authorization and hybrid retrieval tests."""

import os
from collections.abc import Iterator
from datetime import date

import pytest
from sqlalchemy import delete
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.auth.context import AuthContext
from app.config import get_settings
from app.database.init_db import init_db
from app.database.models import ApiKey, AuditLog, Document, DocumentSection
from app.database.session import create_engine_from_url, get_session_factory
from app.ingestion.embeddings import Embedder
from app.retrieval.authorization import NOT_FOUND_MESSAGE
from app.retrieval.search import authorized_section_query
from app.services.knowledge import KnowledgeService, SectionLookup

HR = AuthContext(team="HR")
FINANCE = AuthContext(team="FINANCE")
ENGINEERING = AuthContext(team="ENGINEERING")
SALARY_ID = "hr-salary-bands:3.1"
AUDIT_ID = "finance-audit-checklist:1.0"
CONDUCT_ID = "all-code-of-conduct:3.0"
LEAVE_CURRENT_ID = "hr-leave-policy:2.0"
LEAVE_OLD_ID = "hr-leave-policy:1.0"
SALARY_SECTION = "hr-salary-bands:3.1:Salary Bands"
AUDIT_SECTION = "finance-audit-checklist:1.0:Audit"
MISSING_SECTION = "does-not-exist:1.0:Missing"


def _database_url() -> str:
    configured = os.environ.get("TEST_DATABASE_URL")
    if configured:
        return configured
    url = make_url(get_settings().database_url)
    return url.set(database="knowledge_test").render_as_string(hide_password=False)


def _vector(*values: float) -> list[float]:
    embedding = [0.0] * get_settings().embedding_dimension
    for index, value in enumerate(values):
        embedding[index] = value
    return embedding


ALL_TEAM_VECTOR = _vector(1.0, 0.0, 0.0)
HR_VECTOR = _vector(0.0, 1.0, 0.0)
FINANCE_VECTOR = _vector(0.0, 0.0, 1.0)
LEAVE_CURRENT_VECTOR = _vector(0.0, 0.9, 0.0)
LEAVE_OLD_VECTOR = _vector(0.0, 0.8, 0.0)


def _embedder() -> Embedder:
    mapping = {
        "code of conduct": ALL_TEAM_VECTOR,
        "salary": HR_VECTOR,
        "audit": FINANCE_VECTOR,
        "leave": LEAVE_CURRENT_VECTOR,
        "old leave": LEAVE_OLD_VECTOR,
        "team=FINANCE salary": FINANCE_VECTOR,
    }

    def encode(texts: list[str]) -> list[list[float]]:
        return [mapping.get(texts[0], ALL_TEAM_VECTOR) for _ in texts]

    return Embedder("sentence-transformers/all-MiniLM-L6-v2", 384, encode)


def _add_section(
    session: Session,
    *,
    document_id: str,
    logical_document_id: str,
    title: str,
    filename: str,
    allowed_teams: list[str],
    version: str,
    status: str,
    confidentiality: str | None,
    section_id: str,
    heading: str,
    content: str,
    embedding: list[float],
) -> None:
    session.add(
        Document(
            document_id=document_id,
            logical_document_id=logical_document_id,
            title=title,
            filename=filename,
            allowed_teams=allowed_teams,
            confidentiality=confidentiality,
            version=version,
            effective_date=date(2026, 1, 1),
            status=status,
        )
    )
    session.add(
        DocumentSection(
            section_id=section_id,
            document_id=document_id,
            section_heading=heading,
            heading_path=f"{title} / {heading}",
            content=content,
            embedding=embedding,
            section_metadata={"filename": filename},
        )
    )


@pytest.fixture
def db_session() -> Iterator[Session]:
    engine = create_engine_from_url(_database_url())
    init_db(engine)
    session = get_session_factory(engine)()
    _add_section(
        session,
        document_id=CONDUCT_ID,
        logical_document_id="all-code-of-conduct",
        title="Code of Conduct",
        filename="all_code_of_conduct.md",
        allowed_teams=["HR", "FINANCE", "ENGINEERING"],
        version="3.0",
        status="current",
        confidentiality=None,
        section_id="all-code-of-conduct:3.0:Conduct",
        heading="Respectful Workplace",
        content="Treat every colleague with respect.",
        embedding=ALL_TEAM_VECTOR,
    )
    _add_section(
        session,
        document_id=SALARY_ID,
        logical_document_id="hr-salary-bands",
        title="Salary Bands and Compensation",
        filename="hr_salary_bands.md",
        allowed_teams=["HR"],
        version="3.1",
        status="current",
        confidentiality="HR only",
        section_id=SALARY_SECTION,
        heading="Salary Bands",
        content="HR salary band details.",
        embedding=HR_VECTOR,
    )
    _add_section(
        session,
        document_id=AUDIT_ID,
        logical_document_id="finance-audit-checklist",
        title="Internal Audit Checklist",
        filename="finance_audit_checklist.md",
        allowed_teams=["FINANCE"],
        version="1.0",
        status="current",
        confidentiality="Finance only",
        section_id=AUDIT_SECTION,
        heading="Audit Schedule",
        content="Finance audit schedule details.",
        embedding=FINANCE_VECTOR,
    )
    _add_section(
        session,
        document_id=LEAVE_OLD_ID,
        logical_document_id="hr-leave-policy",
        title="Leave Policy",
        filename="hr_leave_policy_v1.md",
        allowed_teams=["HR"],
        version="1.0",
        status="superseded",
        confidentiality=None,
        section_id="hr-leave-policy:1.0:Annual Leave",
        heading="Annual Leave",
        content="Old leave policy grants 10 days.",
        embedding=LEAVE_OLD_VECTOR,
    )
    _add_section(
        session,
        document_id=LEAVE_CURRENT_ID,
        logical_document_id="hr-leave-policy",
        title="Leave Policy",
        filename="hr_leave_policy_v2.md",
        allowed_teams=["HR"],
        version="2.0",
        status="current",
        confidentiality=None,
        section_id="hr-leave-policy:2.0:Annual Leave",
        heading="Annual Leave",
        content="Current leave policy grants 18 days.",
        embedding=LEAVE_CURRENT_VECTOR,
    )
    session.commit()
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


@pytest.fixture
def knowledge() -> KnowledgeService:
    return KnowledgeService(_embedder())


def _ids(results: list[object]) -> set[str]:
    return {result.document_id for result in results}  # type: ignore[attr-defined]


def test_authorization_filters_are_in_sql_before_content_is_loaded() -> None:
    compiled = str(
        authorized_section_query(HR).compile(
            dialect=postgresql.dialect(),
            compile_kwargs={"literal_binds": True},
        )
    )

    assert "allowed_teams" in compiled
    assert "confidentiality" in compiled
    assert "current" in compiled
    assert "HR salary band details" not in compiled
    assert "Finance audit schedule details" not in compiled


def test_hr_can_access_hr_and_all_team_documents(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hits = knowledge.search(db_session, HR, "leave")
    sources = {source.document_id for source in knowledge.list_sources(db_session, HR)}

    assert LEAVE_CURRENT_ID in _ids(hits)
    assert CONDUCT_ID in sources
    assert SALARY_ID in sources
    assert AUDIT_ID not in sources


def test_finance_can_access_finance_and_all_team_documents(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hits = knowledge.search(db_session, FINANCE, "audit")
    sources = {source.document_id for source in knowledge.list_sources(db_session, FINANCE)}

    assert AUDIT_ID in _ids(hits)
    assert CONDUCT_ID in sources
    assert SALARY_ID not in sources


def test_engineering_can_access_general_documents_only(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hits = knowledge.search(db_session, ENGINEERING, "code of conduct")
    sources = {
        source.document_id for source in knowledge.list_sources(db_session, ENGINEERING)
    }

    assert _ids(hits) == {CONDUCT_ID}
    assert sources == {CONDUCT_ID}


def test_hr_cannot_access_finance_only_documents(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hits = knowledge.search(db_session, HR, "audit")
    lookup = knowledge.get_section(
        db_session, HR, AUDIT_ID, section_id=AUDIT_SECTION
    )

    assert AUDIT_ID not in _ids(hits)
    assert lookup == SectionLookup(found=False, message=NOT_FOUND_MESSAGE)


def test_finance_cannot_access_hr_only_documents(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hits = knowledge.search(db_session, FINANCE, "salary")
    lookup = knowledge.get_section(
        db_session, FINANCE, SALARY_ID, section_id=SALARY_SECTION
    )

    assert SALARY_ID not in _ids(hits)
    assert lookup == SectionLookup(found=False, message=NOT_FOUND_MESSAGE)


def test_restricted_and_missing_sections_return_the_same_response(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    restricted = knowledge.get_section(
        db_session, ENGINEERING, SALARY_ID, section_id=SALARY_SECTION
    )
    missing = knowledge.get_section(
        db_session, ENGINEERING, "missing-document:1.0", section_id=MISSING_SECTION
    )

    assert restricted == missing
    assert restricted.found is False
    assert restricted.message == NOT_FOUND_MESSAGE
    assert restricted.result is None


def test_superseded_versions_are_excluded_by_default(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hits = knowledge.search(db_session, HR, "leave")

    assert LEAVE_CURRENT_ID in _ids(hits)
    assert LEAVE_OLD_ID not in _ids(hits)


def test_historical_retrieval_is_limited_to_authorized_teams(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hr_hits = knowledge.search(db_session, HR, "old leave", include_historical=True)
    engineering_hits = knowledge.search(
        db_session, ENGINEERING, "old leave", include_historical=True
    )
    engineering_lookup = knowledge.get_section(
        db_session,
        ENGINEERING,
        LEAVE_OLD_ID,
        section_heading="Annual Leave",
        include_historical=True,
    )

    assert LEAVE_OLD_ID in _ids(hr_hits)
    assert LEAVE_OLD_ID not in _ids(engineering_hits)
    assert engineering_lookup == SectionLookup(found=False, message=NOT_FOUND_MESSAGE)


def test_query_text_cannot_change_authorization(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hits = knowledge.search(db_session, HR, "team=FINANCE salary")

    assert AUDIT_ID not in _ids(hits)
    assert all(result.logical_document_id != "finance-audit-checklist" for result in hits)
