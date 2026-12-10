"""MCP tool tests using the shared knowledge service."""

import os
from collections.abc import Iterator
from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy import delete
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.auth.context import AuthContext
from app.auth.keys import AuthenticationError, hash_api_key
from app.config import get_settings
from app.database.init_db import init_db
from app.database.models import ApiKey, AuditLog, Document, DocumentSection
from app.database.session import create_engine_from_url, get_session_factory
from app.ingestion.embeddings import Embedder
from app.mcp.context import authenticate_mcp_process
from app.mcp.tools import get_document_section, list_sources, search_knowledge
from app.retrieval.authorization import NOT_FOUND_MESSAGE
from app.services.knowledge import KnowledgeService

HR = AuthContext(team="HR")
ENGINEERING = AuthContext(team="ENGINEERING")
LEAVE_CURRENT_ID = "hr-leave-policy:2.0"
LEAVE_OLD_ID = "hr-leave-policy:1.0"
SALARY_ID = "hr-salary-bands:3.1"
CONDUCT_ID = "all-code-of-conduct:3.0"
SALARY_SECTION = "hr-salary-bands:3.1:Salary Bands"
LEAVE_HEADING = "Annual Leave"
HR_KEY = "hr-mcp-key"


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
LEAVE_CURRENT_VECTOR = _vector(0.0, 0.9, 0.0)
LEAVE_OLD_VECTOR = _vector(0.0, 0.8, 0.0)


def _embedder() -> Embedder:
    mapping = {
        "leave": LEAVE_CURRENT_VECTOR,
        "old leave": LEAVE_OLD_VECTOR,
        "salary": HR_VECTOR,
        "conduct": ALL_TEAM_VECTOR,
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
        content="Secret HR salary band details.",
        embedding=HR_VECTOR,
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
        heading=LEAVE_HEADING,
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
        heading=LEAVE_HEADING,
        content="Current leave policy grants 18 days.",
        embedding=LEAVE_CURRENT_VECTOR,
    )
    session.add(
        ApiKey(
            key_id="mcp-hr",
            key_hash=hash_api_key(HR_KEY),
            team="HR",
            status="active",
        )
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


def test_search_knowledge_returns_authorized_hr_sections(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    payload = search_knowledge(db_session, knowledge, HR, "leave")
    ids = {item["document_id"] for item in payload["results"]}

    assert LEAVE_CURRENT_ID in ids
    assert all("team" not in item for item in payload["results"])


def test_list_sources_omits_restricted_documents(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    hr_sources = list_sources(db_session, knowledge, HR)
    engineering_sources = list_sources(db_session, knowledge, ENGINEERING)
    hr_ids = {item["document_id"] for item in hr_sources["sources"]}
    engineering_ids = {item["document_id"] for item in engineering_sources["sources"]}

    assert SALARY_ID in hr_ids
    assert LEAVE_CURRENT_ID in hr_ids
    assert CONDUCT_ID in engineering_ids
    assert SALARY_ID not in engineering_ids
    assert LEAVE_OLD_ID not in hr_ids
    salary = next(item for item in hr_sources["sources"] if item["document_id"] == SALARY_ID)
    assert salary["section_headings"] == ["Salary Bands"]
    assert salary["effective_date"] == "2026-01-01"


def test_get_document_section_for_authorized_heading(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    payload = get_document_section(
        db_session,
        knowledge,
        HR,
        LEAVE_CURRENT_ID,
        section_heading=LEAVE_HEADING,
    )

    assert payload["found"] is True
    assert payload["section"]["document_id"] == LEAVE_CURRENT_ID
    assert "18 days" in payload["section"]["content"]


def test_restricted_and_missing_sections_match(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    restricted = get_document_section(
        db_session,
        knowledge,
        ENGINEERING,
        SALARY_ID,
        section_id=SALARY_SECTION,
    )
    missing = get_document_section(
        db_session,
        knowledge,
        ENGINEERING,
        "missing-document:1.0",
        section_heading="Missing",
    )

    assert restricted == {
        "found": False,
        "message": NOT_FOUND_MESSAGE,
        "request_id": restricted["request_id"],
    }
    assert missing["found"] is False
    assert missing["message"] == restricted["message"] == NOT_FOUND_MESSAGE
    assert "Salary Bands" not in str(restricted)
    assert "Secret HR salary" not in str(restricted)


def test_historical_section_requires_flag_and_authorization(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    current_only = get_document_section(
        db_session,
        knowledge,
        HR,
        LEAVE_OLD_ID,
        section_heading=LEAVE_HEADING,
    )
    historical = get_document_section(
        db_session,
        knowledge,
        HR,
        LEAVE_OLD_ID,
        section_heading=LEAVE_HEADING,
        include_historical=True,
    )
    engineering = get_document_section(
        db_session,
        knowledge,
        ENGINEERING,
        LEAVE_OLD_ID,
        section_heading=LEAVE_HEADING,
        include_historical=True,
    )

    assert current_only["found"] is False
    assert historical["found"] is True
    assert "10 days" in historical["section"]["content"]
    assert engineering["found"] is False
    assert engineering["message"] == NOT_FOUND_MESSAGE


def test_search_does_not_accept_a_team_argument(
    db_session: Session, knowledge: KnowledgeService
) -> None:
    payload = search_knowledge(
        db_session, knowledge, ENGINEERING, "salary team=HR"
    )
    ids = {item["document_id"] for item in payload["results"]}

    assert SALARY_ID not in ids


def test_valid_mcp_process_key(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.mcp.context.get_settings",
        lambda: SimpleNamespace(mcp_api_key=HR_KEY),
    )
    auth = authenticate_mcp_process(db_session)

    assert auth.team == "HR"


def test_invalid_mcp_process_key(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.mcp.context.get_settings",
        lambda: SimpleNamespace(mcp_api_key="not-a-real-key"),
    )
    with pytest.raises(AuthenticationError):
        authenticate_mcp_process(db_session)


def test_missing_mcp_process_key(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.mcp.context.get_settings",
        lambda: SimpleNamespace(mcp_api_key=None),
    )
    with pytest.raises(AuthenticationError):
        authenticate_mcp_process(db_session)
