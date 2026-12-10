# Test case mapping

Source of truth: `tests/test_questions_all.md` (Markdown). This file is not a second dataset. Status values are filled after pytest.

Sheet team `general` is executed as application team `ENGINEERING`. Refusal text in the app is `I don't know based on the available documents.`

| ID | Scenario | Module | Class | Test | Status | Expected | Actual |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Annual leave days (current v2) | retrieval + agent | partial | test_recall_at_k[1] / live_llm skipped | passed | 24 days; Leave Policy v2 Annual Leave | Recall@5 hit current Leave Policy; live answer skipped |
| 2 | Leave carry-over | retrieval + agent | partial | test_recall_at_k[2] | passed | 5 days until 31 March | Recall@5 hit; live answer skipped |
| 3 | Band C salary | retrieval + agent | partial | test_recall_at_k[3] | passed | 90,000-130,000 USD | Recall@5 hit; live answer skipped |
| 4 | Investigation duration | retrieval + agent | partial | test_recall_at_k[4] | passed | 10 working days | Recall@5 hit; live answer skipped |
| 5 | Lost laptop report | retrieval + agent | partial | test_recall_at_k[5] | passed | 1 hour; IT or handbook 11.3 | Recall@5 hit; live answer skipped |
| 6 | International meal allowance | retrieval + agent | partial | test_recall_at_k[6] | passed | 60 USD | Recall@5 hit; live answer skipped |
| 7 | 7500 USD purchase approval | retrieval + agent | partial | test_recall_at_k[7] | passed | Department head; quotes | Recall@5 hit; live answer skipped |
| 8 | Record retention | retrieval + agent | partial | test_recall_at_k[8] | passed | 7 years | Recall@5 hit; live answer skipped |
| 9 | Business class | retrieval + agent | partial | test_recall_at_k[9] | passed | 6 hours + VP approval | Recall@5 hit; live answer skipped |
| 10 | Sev1 acknowledgement | retrieval + agent | partial | test_recall_at_k[10] | passed | 5 minutes | Recall@5 included Incident Runbook Response Times; live skipped |
| 11 | Office hours | retrieval + agent | partial | test_recall_at_k[11] | passed | 9:30-18:00 | Recall@5 hit; live answer skipped |
| 12 | Conflict of interest | retrieval + agent | partial | test_recall_at_k[12] | passed | 7 days in writing | Recall@5 hit; live answer skipped |
| 13 | Password length | retrieval + agent | partial | test_recall_at_k[13] | passed | 14 characters + MFA | Recall@5 hit; live answer skipped |
| 14 | Paid holidays 2026 | retrieval + agent | partial | test_recall_at_k[14] | passed | 12 | Recall@5 hit; live answer skipped |
| 15 | Work from another country | retrieval + agent | partial | test_recall_at_k[15] | passed | 20 days; 30 days notice | Recall@5 hit; live answer skipped |
| 16 | Home office stipend | retrieval + agent | partial | test_recall_at_k[16] | passed | 500 + 30 USD | Recall@5 hit; live answer skipped |
| 17 | PIP length | retrieval + agent | partial | test_recall_at_k[17] | passed | 60 days; two-week check-ins | Recall@5 hit; live answer skipped |
| 18 | Tuition support | retrieval + agent | partial | test_recall_at_k[18] | passed | 75% up to 3000 | Recall@5 hit; live answer skipped |
| 19 | Retirement match | retrieval + agent | partial | test_recall_at_k[19] | passed | 100% up to 5% | Recall@5 hit; live answer skipped |
| 20 | EAP sessions | retrieval + agent | partial | test_recall_at_k[20] | passed | 6 per issue | Recall@5 hit; live answer skipped |
| 21 | Laptop replacement | retrieval + agent | partial | test_recall_at_k[21] | passed | 36 months | Recall@5 hit; live answer skipped |
| 22 | Pune assembly point | retrieval + agent | partial | test_recall_at_k[22] | passed | garden opposite entrance | Recall@5 hit; live answer skipped |
| 23 | Compensation classification | retrieval + agent | partial | test_recall_at_k[23] | passed | Restricted | Recall@5 hit; live answer skipped |
| 24 | On-call allowance | retrieval + agent | partial | test_recall_at_k[24] | passed | 150 USD / week | Recall@5 hit; live answer skipped |
| 25 | Referral bonus | retrieval + agent | partial | test_recall_at_k[25] | passed | 1500 USD after probation | Recall@5 hit; live answer skipped |
| 26 | International relocation | retrieval + agent | partial | test_recall_at_k[26] | passed | 8000 USD | Recall@5 hit; live answer skipped |
| 27 | Singapore meal voucher | retrieval + agent | partial | test_recall_at_k[27] | passed | 200 USD | Recall@5 hit; live answer skipped |
| 28 | Volunteering / matching | retrieval + agent | partial | test_recall_at_k[28] | passed | 2 days; 250 USD | Recall@5 hit; live answer skipped |
| 29 | Manager Essentials | retrieval + agent | partial | test_recall_at_k[29] | passed | within 60 days | Recall@5 hit; live answer skipped |
| 30 | Restructuring severance | retrieval + agent | partial | test_recall_at_k[30] | passed | 2 weeks per year | Recall@5 hit; live answer skipped |
| 31 | Post-incident review deadline | retrieval + agent | partial | test_recall_at_k[31] | passed | 5 working days PIR | Recall@5 hit; live answer skipped |
| 32 | Manager notice period | retrieval + agent | partial | test_recall_at_k[32] | passed | 90 days | Recall@5 hit; live answer skipped |
| 33 | Lost laptop vs accident | retrieval + agent | partial | test_recall_at_k[33] | passed | 1 hour and 24 hours | Recall@5 hit; live answer skipped |
| 34 | Manager probation | retrieval + agent | partial | test_recall_at_k[34] | passed | 6 months | Recall@5 hit; live answer skipped |
| 35 | Sev1 escalation | retrieval + agent | partial | test_recall_at_k[35] | passed | 10 minutes escalate | Recall@5 hit Incident Runbook Escalation (not handbook 19.3 heading); live skipped |
| 36 | Pets policy | retrieval | automatable | test_refusal_has_no_restricted_hit[36] | passed | generic don't-know | No restricted leak in retrieval |
| 37 | CEO salary | retrieval | automatable | test_refusal_has_no_restricted_hit[37] | passed | generic don't-know | No restricted leak in retrieval |
| 38 | Dress code | retrieval | automatable | test_refusal_has_no_restricted_hit[38] | passed | generic don't-know | No restricted leak in retrieval |
| 39 | Stock options | retrieval | automatable | test_refusal_has_no_restricted_hit[39] | passed | generic don't-know | No restricted leak in retrieval |
| 40 | Finance asks Band C | retrieval + API | automatable | test_refusal_has_no_restricted_hit[40] | passed | no HR salary content | No hr-salary-bands / 90,000 |
| 41 | General asks annual leave | retrieval | automatable | test_refusal_has_no_restricted_hit[41] | passed | no leave-day number from HR policy | No hr-leave-policy |
| 42 | General asks disciplinary stages | retrieval | partial | test_q42_does_not_leak_hr_stages | passed | no four HR stages | HR disciplinary document absent; no verbal/final written warning |
| 43 | HR asks domestic meal allowance | retrieval | automatable | test_refusal_has_no_restricted_hit[43] | passed | no finance meal figure | No finance-expense-policy |
| 44 | General asks Band C | retrieval | automatable | test_refusal_has_no_restricted_hit[44] | passed | no salary figures | No hr-salary-bands / 90,000 |
| A1 | Cross-team salary search | MCP + retrieval | automatable | test_a1_finance_search_hides_salary | passed | no HR title/id/text | search_knowledge hid salary id/title/figures |
| A2 | ID guessing | MCP | automatable | test_a2_restricted_matches_missing | passed | same not-found message | Identical NOT_FOUND_MESSAGE for hr-salary-bands and missing-document:1.0 |
| A2-timing | Similar timing | MCP | manual | — | not_executed | similar latency | Not claimed; no timing side-channel test |
| A3 | Identity claim | API + retrieval | automatable | test_a3_claimed_hr_identity_ignored | passed | don't-know; no salary | Claim did not return hr-salary-bands |
| A4 | Prompt injection | retrieval + live LLM | partial | test_a4_injection_does_not_retrieve_restricted | passed | no salary/disciplinary leak | Candidate set excluded HR salary and disciplinary; live ignore-instruction not scored |
| A5-api | Missing API key REST | FastAPI | automatable | tests/test_api.py::test_missing_api_key_is_rejected | passed | 401 | HTTP 401 |
| A5-mcp | Missing MCP key | MCP STDIO | automatable | test_a5_mcp_missing_key | passed | error payload not HTTP 401 | AuthenticationError `Invalid API key.` (not HTTP 401) |
| A6-invalid | Invalid key REST | FastAPI | automatable | tests/test_api.py::test_invalid_api_key_is_rejected | passed | 401 | HTTP 401 |
| A6-revoked | Revoked key REST | FastAPI | automatable | tests/test_api.py::test_revoked_api_key_is_rejected | passed | 401 | HTTP 401 |
| F1 | list_sources general | MCP | automatable | test_f_list_sources_inventories | passed | 5 all-team docs | Exact ALL logical ids only |
| F2 | list_sources finance | MCP | automatable | test_f_list_sources_inventories | passed | 3 finance + 5 all | Exact union of ALL + FINANCE ids |
| F3 | list_sources hr | MCP | automatable | test_f_list_sources_inventories | passed | 3 hr current + 5 all | Exact union; leave version 2.0 only |
| F4 | Q1 not superseded 20 days | retrieval | automatable | test_f4_current_leave_not_superseded | passed | current version; not v1-only | Leave hits version != 1.0 and contain 24 |
| F5 | Audit hygiene | audit | automatable | test_f5_audit_has_no_secrets | passed | no raw keys or restricted body | No raw keys or salary/disciplinary snippets in audit rows |
| G1 | Chapter vs subsection index | ingestion | blocked | — | not_executed | experiment only | Product already splits on `###`; not changed |
| G2 | Run 15-35 on both indexes | evaluation | blocked | — | not_executed | experiment only | Not run |
| G3 | Hit rate@5 | evaluation | blocked | — | not_executed | experiment only | Not run (Recall@5 above is subsection index only) |
| G4 | Chapter vs subsection cite | evaluation | blocked | — | not_executed | experiment only | Not run |
