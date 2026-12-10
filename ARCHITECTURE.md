# Architecture

Secure Knowledge Assistant is a modular monolith. FastAPI (`POST /ask`) and the MCP STDIO server call the same `KnowledgeService`. Team identity comes from a hashed API key. Authorization runs in SQL before retrieval. The LLM never decides access.

```mermaid
flowchart TB
  md["Markdown in documents/"]
  ingest["Ingestion: headings plus MiniLM-L6-v2"]
  pg[("PostgreSQL plus pgvector")]
  rest["FastAPI GET /health POST /ask"]
  mcp["MCP STDIO: search get_section list_sources"]
  auth["Auth: SHA-256 API key to team"]
  ks["KnowledgeService"]
  hybrid["Hybrid rank: cosine then BM25 fusion"]
  agent["LangGraph: retrieve grade rewrite generate"]
  ollama["Ollama llama3.2"]

  md --> ingest --> pg
  rest --> auth --> agent
  agent --> ks
  agent --> ollama
  mcp --> auth
  mcp --> ks
  ks --> hybrid --> pg
```

## Modules

| Module | Responsibility |
| --- | --- |
| `app/api` | FastAPI routes and request schemas |
| `app/auth` | API-key hashing, team resolution, demo key seed |
| `app/database` | SQLAlchemy models, pgvector `Vector(384)` |
| `app/ingestion` | Markdown split, embeddings |
| `app/retrieval` | Access filters first, then hybrid search |
| `app/services` | Shared knowledge operations |
| `app/agent` | LangGraph ask workflow, at most one rewrite |
| `app/mcp` | Thin FastMCP tools over `KnowledgeService` |
| `app/audit` | Redacted call logging |

## Runtime

- Python 3.12, FastAPI, FastMCP
- PostgreSQL 16 with pgvector (HNSW, cosine)
- `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions)
- Hybrid retrieval: 20 vector candidates, BM25 on that set, **0.6 vector / 0.4 BM25**, top 5
- LangGraph + Ollama `llama3.2` for `/ask` only
- Configuration from environment variables

Source documents are Markdown. PDF and DOCX parsing are out of scope.

## Data model

- `documents`: one **version** (`document_id` = `{logical_id}:{version}`), `allowed_teams`, `confidentiality`, `status` current or superseded
- `document_sections`: heading path, content, embedding
- `api_keys`: hash only, team, active or revoked
- `audit_logs`: team, operation, truncated query, outcome — no raw keys or document bodies

## Clients

| Client | Behavior |
| --- | --- |
| `POST /ask` | LangGraph answers with citations or a generic refusal |
| MCP tools | Raw authorized sections; the client LLM (Cursor / Inspector) writes prose |
| MCP identity | One `MCP_API_KEY` per process, one team |

Restricted and missing lookups share the same not-found / don't-know message.
