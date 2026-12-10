
# Testing and Evaluation — Secure Knowledge Assistant

Perform comprehensive testing of the Secure Knowledge Assistant using the existing dedicated test sheet containing the project's scenarios and test cases.

IMPORTANT:
The project already has a dedicated test sheet.
Do not create a duplicate evaluation dataset or independently invent another set of test scenarios.

The existing test sheet is the primary source of truth for functional and security test coverage.

## 1. First: inspect the project and test sheet

Before implementing anything:

Read:
- AGENTS.md
- All applicable .cursor/rules/
- All application modules
- Database models
- documents/manifest.json
- Existing Markdown source documents
- Ingestion implementation
- Retrieval and authorization implementation
- LangGraph workflow
- FastAPI endpoints
- MCP tools
- Existing automated tests
- The dedicated test sheet and any related test documentation

Locate the existing test sheet in the project.

Inspect its actual format and structure.

It may be an Excel, CSV, Markdown or other supported file.

Do not assume its filename, columns or layout.

Identify:
- Total number of test scenarios.
- Test case IDs, if available.
- Test case descriptions.
- Preconditions.
- Input questions or requests.
- Expected results.
- Expected team or user role.
- Expected document/section, where applicable.
- Positive test cases.
- Negative test cases.
- Security and authorization cases.
- Version-specific scenarios.
- Expected refusal behavior.

If any test case is ambiguous or incomplete, identify it in the report instead of inventing an expected result.

Do not modify or overwrite the original test sheet.

## 2. Create a test case mapping

Create:

evaluation/test-case-mapping.md

Map every test case from the existing test sheet to:

- Test case ID.
- Scenario description.
- Application module.
- Automated or manual test.
- Test file/function where implemented.
- Execution status.
- Expected result.
- Actual result.

Use the original test case IDs wherever available.

Ensure every test case is accounted for.

Classify test cases as:
- Automatable
- Manual
- Partially automatable
- Blocked due to missing prerequisites

Do not silently skip any test case.

## 3. Automated test implementation

Implement automated tests based on the actual scenarios in the test sheet.

Organize tests logically under tests/.

Cover the relevant modules:

### Document ingestion
- Manifest validation.
- Markdown parsing.
- Heading-aware section splitting.
- Embedding generation.
- Database persistence.
- Document version handling.
- Repeated ingestion.
- Missing or invalid documents.

### Retrieval and security
- Team authorization.
- Hybrid retrieval.
- Reranking.
- Current and superseded versions.
- Restricted document access.
- Missing document behavior.
- Generic not-found responses.

### LangGraph
- Query retrieval.
- Relevance grading.
- Query rewriting.
- Maximum one rewrite.
- Citation generation.
- Refusal behavior.
- Unsupported questions.

### FastAPI
- GET /health.
- POST /ask.
- Authentication failures.
- Invalid request body.
- Successful responses.
- Refusal responses.
- Citation structure.
- Error handling.

### MCP
- search_knowledge.
- get_document_section.
- list_sources.
- Authentication.
- Team restrictions.
- Missing/restricted resource behavior.

Do not implement tests for scenarios that contradict the actual project requirements.

If the test sheet specifies different behavior, flag the discrepancy for review rather than silently changing either the application or test expectations.

## 4. Mandatory security validation

Ensure the existing test sheet's security scenarios are included.

Additionally, verify these core security requirements if they are not already covered:

- HR cannot access Finance-only documents.
- Finance cannot access HR-only documents.
- Engineering cannot access restricted HR or Finance documents.
- Authorized teams can access their permitted documents.
- General documents are accessible to all configured teams.
- Restricted and genuinely missing documents return the same generic external response.
- Superseded documents are not returned as current.
- Historical versions are accessible only when authorized.
- User-provided team names cannot override authenticated identity.
- MCP tool arguments cannot bypass authorization.
- Prompt injection inside source documents cannot override application instructions.
- Raw API keys never appear in logs.
- Restricted document content never reaches unauthorized users or the LLM.

Do not weaken or remove security checks to make tests pass.

## 5. Test execution

Run the automated test suite using pytest.

Example:

uv run pytest -v

Also run:

uv run ruff check .

Run any existing type checks if configured.

For each test:
- Record its test case ID.
- Record pass/fail/blocked status.
- Capture the actual result.
- Record failure details.
- Identify the affected application module.

Use mocked LLM responses where appropriate for repeatable unit and API tests.

Also run integration tests against the actual local database and embedding implementation where practical.

Do not claim that an integration test passed if it was only mocked.

Do not fabricate test results.

## 6. Evaluation metrics

Where the existing test sheet provides suitable expected answers and source references, calculate:

### Retrieval
- Recall@k.
- Relevant source retrieval rate.
- Expected document retrieval success.

### Answer quality
- Answer correctness.
- Citation correctness.
- Unsupported answer/refusal behavior.

### Security
- Total unauthorized access attempts tested.
- Unauthorized access attempts blocked.
- Unauthorized content exposure.

Explain how each metric is calculated.

Do not calculate accuracy from incomplete or ambiguous expected results.

Clearly distinguish:
- Automated measurements.
- Manual assessments.
- Mocked tests.
- Actual integration tests.

## 7. Test execution report

Generate:

evaluation/report.md

The report must include:

1. Test sheet filename and format.
2. Total test cases identified.
3. Total automated test cases.
4. Total manual test cases.
5. Partially automatable cases.
6. Blocked test cases.
7. Passed test cases.
8. Failed test cases.
9. Not executed test cases.
10. Retrieval evaluation results, where measurable.
11. Answer and citation evaluation results.
12. Security validation results.
13. Failed test case IDs and failure explanations.
14. Known limitations.
15. Recommended fixes.

Also update:

evaluation/test-case-mapping.md

with the actual execution results.

Preserve the original test sheet unchanged.

## 8. Final quality check

Run:

uv run pytest -v
uv run ruff check .

Run available type checks.

Fix genuine implementation issues identified by the tests.

Do not:
- Delete failing tests.
- Weaken assertions.
- Change expected results just to achieve a passing status.
- Fabricate successful results.
- Ignore unexecuted test cases.

If a failure is caused by an incorrect or ambiguous test case, document it separately.

## 9. Final report to me

Provide a concise summary containing:

- Test sheet discovered and its format.
- Number of test cases.
- Number passed, failed, blocked and not executed.
- Automated versus manual coverage.
- Security test results.
- Important defects found.
- Files created or modified.
- Exact commands used.
- Remaining work.

Do not start unrelated feature development during this testing phase.