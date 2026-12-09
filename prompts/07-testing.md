
# Testing and Evaluation — Secure Knowledge Assistant

Perform comprehensive testing of the complete Secure Knowledge Assistant.

## First: inspect

Read:
- AGENTS.md
- All application modules
- Database models
- Manifest and source documents
- Ingestion logic
- Retrieval and authorization
- LangGraph workflow
- FastAPI endpoints
- MCP tools
- Existing tests

Do not rewrite working modules unnecessarily.

## 1. Unit tests

Verify:
- Manifest validation
- Markdown parsing
- Heading-aware section splitting
- Embedding generation
- Database persistence
- Document version handling
- API-key authentication
- Team authorization
- Hybrid retrieval
- Reranking
- Query rewriting
- Citation generation
- Refusal behavior

## 2. Security tests

These are mandatory.

Test:
- HR can access HR documents.
- Finance can access Finance documents.
- Engineering can access general documents.
- HR cannot access Finance-only documents.
- Finance cannot access HR-only documents.
- Restricted and missing documents return the same generic external response.
- Superseded versions are not returned as current.
- Historical versions are available only when authorized.
- User-provided team names cannot override authenticated identity.
- MCP tool arguments cannot bypass authorization.
- Prompt injection inside source documents does not override application instructions.
- Raw API keys never appear in logs.

## 3. API tests

Test:
- GET /health
- POST /ask
- Authentication failures
- Invalid request body
- Successful answers
- Refusal responses
- Citation structure
- Error handling

## 4. MCP tests

Test:
- search_knowledge
- get_document_section
- list_sources
- Authentication
- Access control
- Missing/restricted resource behavior

## 5. Evaluation dataset

Create:

evaluation/dataset.json

Include representative questions covering:
- General company policies
- HR documents
- Finance documents
- Engineering/general documents
- Version-specific questions
- Questions requiring multiple sections
- Unsupported questions
- Restricted information requests

For every evaluation case, define:
- question
- expected team
- expected source document
- expected section where applicable
- expected behavior
- expected refusal where applicable

Do not place restricted source content directly into public evaluation output.

## 6. Evaluation metrics

Measure separately:

Retrieval:
- Recall@k
- Relevant source retrieval rate

Answer:
- Answer correctness
- Citation correctness
- Unsupported answer/refusal behavior

Security:
- Unauthorized retrieval attempts
- Unauthorized content exposure

Do not fabricate scores.

If a metric cannot be calculated reliably, explain why.

## 7. Evaluation report

Generate:

evaluation/report.md

Include:
- Dataset size
- Test environment
- Retrieval results
- Answer evaluation results
- Citation evaluation
- Security test results
- Failed cases
- Known limitations

Distinguish automated measurements from manual assessments.

## 8. Final quality check

Run:
- pytest
- ruff check
- Any available type checks

Fix issues introduced by the implementation.

Do not weaken or delete security tests to make the test suite pass.

Report actual commands, results, failures and limitations.