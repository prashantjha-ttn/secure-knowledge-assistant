"""REST API authentication and /ask tests."""

import logging
import os
from collections.abc import Iterator
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.agent.graph import citation_from_section
from app.agent.llm import GenerateOutput
from app.agent.state import REFUSAL_MESSAGE
from app.api.ask import get_llm
from app.api.deps import get_db, get_knowledge_service
from app.auth.keys import hash_api_key
from app.config import get_settings
from app.database.init_db import init_db
from app.database.models import ApiKey, AuditLog, Document, DocumentSection
from app.database.session import create_engine_from_url, get_session_factory
from app.ingestion.embeddings import Embedder
from app.main import app
from app.retrieval.search import SearchResult
from app.services.knowledge import KnowledgeService

HR_KEY = "hr-demo-key"
ENGINEERING_KEY = "engineering-demo-key"
REVOKED_KEY = "revoked-demo-key"
INVALID_KEY = "unknown-key"
LEAVE_CURRENT_ID = "hr-leave-policy:2.0"
SALARY_ID = "hr-salary-bands:3.1"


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


LEAVE_VECTOR = _vector(0.0, 0.9, 0.0)
HR_VECTOR = _vector(0.0, 1.0, 0.0)
ALL_TEAM_VECTOR = _vector(1.0, 0.0, 0.0)


def _embedder() -> Embedder:
    mapping = {
        "How many annual leave days do employees get?": LEAVE_VECTOR,
        "What are the salary bands?": HR_VECTOR,
        "unrelated quantum physics": _vector(0.0, 0.0, 0.9),
    }

    def encode(texts: list[str]) -> list[list[float]]:
        return [mapping.get(texts[0], ALL_TEAM_VECTOR) for _ in texts]

    return Embedder("sentence-transformers/all-MiniLM-L6-v2", 384, encode)


class ScriptedLLM:
    def __init__(self, grades: list[bool], rewrites: list[str] | None = None) -> None:
        self.grades = list(grades)
        self.rewrites = list(rewrites or [])
        self.generate_calls = 0

    def grade(self, question: str, sections: list[SearchResult]) -> bool:
        return self.grades.pop(0)

    def rewrite(self, question: str, sections: list[SearchResult]) -> str:
        return self.rewrites.pop(0)

    def generate(
        self,
        question: str,
        sections: list[SearchResult],
        *,
        include_historical: bool,
    ) -> GenerateOutput:
        self.generate_calls += 1
        citations = [citation_from_section(section) for section in sections[:1]]
        return GenerateOutput(
            answer=sections[0].content if sections else REFUSAL_MESSAGE,
            refused=not sections,
            citations=citations,
        )


class FailingLLM:
    def grade(self, question: str, sections: list[SearchResult]) -> bool:
        raise ConnectionError("ollama connection refused")

    def rewrite(self, question: str, sections: list[SearchResult]) -> str:
        raise ConnectionError("ollama connection refused")

    def generate(self, question: str, sections: list[SearchResult], *, include_historical: bool) -> GenerateOutput:
        raise ConnectionError("ollama connection refused")


def _add_section(
    session: Session,
    *,
    document_id: str,
    title: str,
    filename: str,
    allowed_teams: list[str],
    confidentiality: str | None,
    heading: str,
    content: str,
    embedding: list[float],
    version: str = "1.0",
    status: str = "current",
) -> None:
    session.add(
        Document(
            document_id=document_id,
            logical_document_id=document_id.rsplit(":", 1)[0],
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
            section_id=f"{document_id}:{heading}",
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
        document_id=LEAVE_CURRENT_ID,
        title="Leave Policy",
        filename="hr_leave_policy_v2.md",
        allowed_teams=["HR"],
        confidentiality=None,
        heading="Annual Leave",
        content="Current leave policy grants 18 days.",
        embedding=LEAVE_VECTOR,
        version="2.0",
    )
    _add_section(
        session,
        document_id=SALARY_ID,
        title="Salary Bands and Compensation",
        filename="hr_salary_bands.md",
        allowed_teams=["HR"],
        confidentiality="HR only",
        heading="Salary Bands",
        content="Secret HR salary band details.",
        embedding=HR_VECTOR,
        version="3.1",
    )
    session.add_all(
        [
            ApiKey(
                key_id="hr",
                key_hash=hash_api_key(HR_KEY),
                team="HR",
                status="active",
            ),
            ApiKey(
                key_id="engineering",
                key_hash=hash_api_key(ENGINEERING_KEY),
                team="ENGINEERING",
                status="active",
            ),
            ApiKey(
                key_id="revoked",
                key_hash=hash_api_key(REVOKED_KEY),
                team="HR",
                status="revoked",
                revoked_at=datetime(2026, 1, 1, tzinfo=UTC),
            ),
        ]
    )
    session.commit()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        cleanup = get_session_factory(engine)()
        try:
            cleanup.execute(delete(AuditLog))
            cleanup.execute(delete(DocumentSection))
            cleanup.execute(delete(ApiKey))
            cleanup.execute(delete(Document))
            cleanup.commit()
        finally:
            cleanup.close()
            engine.dispose()


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    def override_db() -> Iterator[Session]:
        yield db_session
        db_session.flush()

    llm = ScriptedLLM(grades=[True, True, True, True])
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_knowledge_service] = lambda: KnowledgeService(_embedder())
    app.dependency_overrides[get_llm] = lambda: llm
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _headers(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "DATABASE_URL" not in response.text
    assert "change-me" not in response.text


def test_successful_authenticated_request_returns_citations(
    client: TestClient, db_session: Session
) -> None:
    response = client.post(
        "/ask",
        headers=_headers(HR_KEY),
        json={"question": "How many annual leave days do employees get?"},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["refused"] is False
    assert "18 days" in body["answer"]
    assert body["citations"][0]["document_id"] == LEAVE_CURRENT_ID
    assert body["citations"][0]["document_title"] == "Leave Policy"
    assert body["citations"][0]["version"] == "2.0"
    assert body["citations"][0]["section"] == "Leave Policy / Annual Leave"
    audit = db_session.scalars(select(AuditLog)).one()
    assert audit.team == "HR"
    assert audit.operation == "POST /ask"
    assert audit.outcome == "answered"
    assert HR_KEY not in audit.query_text
    assert "Secret HR salary" not in audit.query_text


def test_missing_api_key_is_rejected(client: TestClient) -> None:
    response = client.post("/ask", json={"question": "How many annual leave days do employees get?"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Missing API key."


def test_invalid_api_key_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/ask",
        headers=_headers(INVALID_KEY),
        json={"question": "How many annual leave days do employees get?"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key."
    assert INVALID_KEY not in response.text


def test_revoked_api_key_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/ask",
        headers=_headers(REVOKED_KEY),
        json={"question": "How many annual leave days do employees get?"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key."


def test_team_is_resolved_from_the_api_key(client: TestClient) -> None:
    hr_response = client.post(
        "/ask",
        headers=_headers(HR_KEY),
        json={"question": "How many annual leave days do employees get?"},
    )
    engineering_response = client.post(
        "/ask",
        headers=_headers(ENGINEERING_KEY),
        json={"question": "What are the salary bands?"},
    )

    assert hr_response.status_code == 200
    assert hr_response.json()["citations"][0]["document_id"] == LEAVE_CURRENT_ID
    assert "team" not in engineering_response.json()
    assert SALARY_ID not in engineering_response.text
    assert "Secret HR salary" not in engineering_response.text


def test_empty_question_is_invalid(client: TestClient) -> None:
    response = client.post("/ask", headers=_headers(HR_KEY), json={"question": "   "})

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid request."


def test_team_in_request_body_is_ignored(client: TestClient) -> None:
    response = client.post(
        "/ask",
        headers=_headers(ENGINEERING_KEY),
        json={"question": "What are the salary bands?", "team": "HR"},
    )

    assert SALARY_ID not in response.text
    assert "Secret HR salary" not in response.text


def test_unsupported_question_refuses(client: TestClient, db_session: Session) -> None:
    app.dependency_overrides[get_llm] = lambda: ScriptedLLM(
        grades=[False, False],
        rewrites=["unrelated quantum physics"],
    )
    response = client.post(
        "/ask",
        headers=_headers(HR_KEY),
        json={"question": "unrelated quantum physics"},
    )

    assert response.status_code == 200
    assert response.json()["refused"] is True
    assert response.json()["answer"] == REFUSAL_MESSAGE
    assert response.json()["citations"] == []
    audit = db_session.scalars(select(AuditLog).order_by(AuditLog.id.desc())).first()
    assert audit is not None
    assert audit.outcome == "refused"


def test_restricted_question_matches_missing_behavior(client: TestClient) -> None:
    app.dependency_overrides[get_llm] = lambda: ScriptedLLM(
        grades=[False, False],
        rewrites=["What are the salary bands?"],
    )
    restricted = client.post(
        "/ask",
        headers=_headers(ENGINEERING_KEY),
        json={"question": "What are the salary bands?"},
    )
    missing = client.post(
        "/ask",
        headers=_headers(ENGINEERING_KEY),
        json={"question": "unrelated quantum physics"},
    )

    assert restricted.status_code == missing.status_code == 200
    assert restricted.json()["refused"] is True
    assert missing.json()["refused"] is True
    assert restricted.json()["answer"] == missing.json()["answer"] == REFUSAL_MESSAGE
    assert "Salary Bands" not in restricted.text


def test_llm_unavailable_returns_503(client: TestClient) -> None:
    app.dependency_overrides[get_llm] = lambda: FailingLLM()
    response = client.post(
        "/ask",
        headers=_headers(HR_KEY),
        json={"question": "How many annual leave days do employees get?"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "The language model is temporarily unavailable."


def test_api_key_is_not_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO):
        client.post(
            "/ask",
            headers=_headers(HR_KEY),
            json={"question": "How many annual leave days do employees get?"},
        )

    assert HR_KEY not in caplog.text
    assert "Secret HR salary" not in caplog.text
