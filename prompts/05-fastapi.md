
# FastAPI Integration — Secure Knowledge Assistant

Implement the REST API using FastAPI.

## First: inspect

Read:
- AGENTS.md
- Existing configuration
- Database and authentication modules
- Retrieval service
- LangGraph workflow
- Existing tests

Do not duplicate retrieval, authorization or answer-generation logic.

## 1. API endpoint

Implement:

POST /ask

Request body:

{
  "question": "What is the leave application process?"
}

The team must NOT be accepted in the request body.

Resolve the authenticated team using the API key.

## 2. API-key authentication

Implement API-key authentication using FastAPI dependencies.

Requirements:
- Read the key from an Authorization header.
- Resolve the key against its stored hash.
- Reject invalid, missing or revoked keys.
- Retrieve the associated team from the database.
- Pass the trusted team context to the LangGraph workflow.
- Never log or return the raw API key.

Use a clear authentication error response.

Do not introduce JWT or OAuth unless genuinely required.

## 3. Response format

Return a structured response:

{
  "answer": "...",
  "citations": [
    {
      "document_title": "...",
      "version": "...",
      "section": "...",
      "document_id": "..."
    }
  ],
  "refused": false
}

Use the actual citation structure returned by the LangGraph workflow.

## 4. Error handling

Handle:
- Missing API key
- Invalid API key
- Revoked API key
- Invalid request
- Database unavailable
- LLM unavailable
- Unexpected internal errors

Do not expose internal exceptions, SQL details, API keys or restricted content.

Restricted and missing document requests must retain the same generic not-found behavior.

## 5. Health endpoint

Implement:

GET /health

Return application health.

Do not expose secrets, environment variables or database credentials.

## 6. Audit logging

Log:
- Timestamp
- Authenticated team
- Endpoint/tool
- Query, subject to safe logging rules
- Outcome
- Request identifier

Never log:
- Raw API keys
- Restricted document content
- Retrieved document text

## 7. API documentation

Use FastAPI's built-in OpenAPI documentation.

Keep request and response schemas clear.

## 8. Testing

Test:
- Successful authenticated request
- Missing API key
- Invalid API key
- Revoked API key
- Team resolution
- Request validation
- Correct citation response
- Unsupported question
- Generic restricted/missing behavior
- Health endpoint

Use mocked LLM calls where appropriate.

Do not implement a separate retrieval or authorization system.

Report endpoints, files changed and test results.