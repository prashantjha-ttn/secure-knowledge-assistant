
# Secure Retrieval and Authorization — Secure Knowledge Assistant

Implement secure document retrieval.

This is a security-critical module.

## First: inspect

Read:
- AGENTS.md
- .cursor/rules/security.mdc
- Database models
- Ingestion implementation
- Manifest metadata
- Existing tests

Understand the actual schema before modifying anything.

## 1. Authentication context

Retrieval must receive a trusted authenticated team context from the backend.

Never accept a team name directly from:
- User questions
- LLM output
- MCP tool arguments
- Arbitrary request metadata

The API key authentication layer will resolve the team.

For local development, allow an explicit test authentication context only in tests.

## 2. Authorization rules

Implement authorization before retrieving or returning document content.

Support:
- Documents accessible to all configured teams.
- HR-only documents.
- Finance-only documents.
- Other explicitly restricted documents.

Check both team/access scope and confidentiality.

A user must not gain access simply because the document is semantically relevant.

Never retrieve unrestricted content first and filter it after sending it to the LLM.

Apply access filters inside the database query.

## 3. Version handling

Default retrieval must use current document versions.

Superseded documents must not appear as current policy answers.

Historical versions may only be retrieved when:
- The user explicitly requests historical information.
- The authenticated team is authorized to access the document.

Keep historical retrieval behavior separate from default retrieval.

## 4. Search implementation

Implement hybrid retrieval using:

1. Semantic vector similarity using pgvector.
2. Keyword search using BM25.
3. A simple combined scoring/reranking strategy.

Keep the ranking logic understandable.

Do not add a separate search infrastructure.

Apply authorization filters to candidates before they are returned to the application.

Use a configurable top_k value.

## 5. Search result format

Return structured results containing:

- document_id
- logical_document_id
- document title
- version
- effective date
- section heading
- heading path
- relevant content
- relevance score
- source filename

Only return fields necessary for answering and citing.

## 6. Generic not-found behavior

Restricted documents and genuinely missing documents must produce the same generic external response.

Do not reveal:
- Whether a restricted document exists.
- Its title.
- Its team.
- Its section names.
- Its content.

Avoid distinguishable error messages that reveal document existence.

## 7. Shared service design

Expose retrieval through a reusable service.

REST and MCP must call this same service.

Do not duplicate authorization or retrieval logic in the API or MCP layer.

## 8. Tests

Test:
- HR can access HR documents.
- Finance can access Finance documents.
- Engineering can access general documents.
- HR cannot access Finance-only documents.
- Finance cannot access HR-only documents.
- Restricted and missing documents produce the same generic response.
- Superseded versions are excluded by default.
- Explicit historical retrieval works only for authorized teams.
- Authorization filters are applied before content is returned.
- LLM output cannot change authorization.

Do not implement LangGraph or MCP in this task.

Report the security behavior and test results.