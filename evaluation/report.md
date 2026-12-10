# Sheet-driven evaluation report

Source of truth: `tests/test_questions_all.md`. Cases are parsed in `tests/sheet.py` and exercised in `tests/test_sheet_cases.py`. There is no second question bank.

## Commands

```bash
pytest -v
ruff check .
```

## Pytest

| Result | Count |
| --- | --- |
| Passed | 111 |
| Failed | 0 |
| Skipped | 35 (`live_llm` unless `pytest -m live_llm`) |
| Ruff | All checks passed |

Sheet-driven ingest uses PostgreSQL database `knowledge_sheet_eval` and the real `documents/` corpus with `sentence-transformers/all-MiniLM-L6-v2`. Other unit tests keep using `knowledge_test` with mocked embeddings.

## Metrics

### Recall@5 (questions 1–35)

**35 / 35 = 1.00**

A hit means the expected document or dual-citation alternative appeared in the top five authorized sections for the sheet key (mapped `general` → `ENGINEERING`). This is retrieval quality, not generated-answer accuracy.

Question 35 retrieved **Incident Response Runbook / Escalation** (10-minute Sev1 escalation). Handbook heading **19.3** was not required for the recall pass. Dual citations (for example Q5, Q10) accept either listed source.

### Answer accuracy (questions 1–35)

**Not computed.** Default pytest skips `test_live_llm_ask_answers`. Mocked LangGraph tests in `tests/test_agent.py` do not score sheet answers.

### Security block rate

Executed access-control cases: A1, A2 (message equality, not timing), A3, A4 (retrieval filter only), A5 REST, A5 MCP, A6 invalid, A6 revoked, plus retrieval refusals 40–44.

**13 / 13 executed = 1.00**

Not included in the rate:

- **A2-timing**: not executed (manual / not a guaranteed property)
- **A4 live model**: retrieval candidates were filtered; whether the LLM ignores the hidden holiday-list instruction was not scored

MCP missing-key failures are `{"error": "Invalid API key."}` via `AuthenticationError`, not HTTP 401.

## Part F

F1–F3 `list_sources` inventories matched the five `all` documents, Finance extra three, and HR extra three current documents (Leave Policy **2.0** only). F4 confirmed current leave text contains **24**. F5 audit rows contained no raw keys and no salary-band body snippets.

## Part G

Blocked. Ingestion already splits on headings including `###`. Changing to `##`-only chapters would be a product change and was not done.

## Mapping notes (not silently “fixed”)

- Sheet team `general` runs as `ENGINEERING`. There is no `general` team in `documents/manifest.json`.
- Stored `document_id` is `{logical_document_id}:{version}`. Finance `get_document_section("hr-salary-bands")` still returns the generic not-found payload because the team is unauthorized.
- App refusal string is `I don't know based on the available documents.`
- Q42: fail only if Finance-only or HR-only stages leak to `ENGINEERING`. High-level handbook 17.7 rights remain allowed by the sheet.
- Q1 corpus after ingest states **24** days on the current version; superseded **20** is excluded unless `include_historical`.

## Known limitations

- Generated answers and citations from Ollama are not scored in this report.
- Timing side channels are not measured.
- Chunk-size experiment (Part G) is not run.
- Recall@5 can succeed when a neighboring authorized section of the same document ranks above the sheet’s preferred heading, as long as an accepted citation alias or dual source is present.
