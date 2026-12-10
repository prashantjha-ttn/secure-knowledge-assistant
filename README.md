# Secure Knowledge Assistant

Team-scoped RAG over Markdown policies. FastAPI and MCP share one knowledge service. Access is decided from a **hashed API key** in SQL, not by the LLM.

```mermaid
flowchart LR
  md["Markdown"] --> ingest["Ingest plus MiniLM 384-d"]
  ingest --> pg[("Postgres pgvector")]
  rest["POST /ask"] --> agent["LangGraph"]
  agent --> ks["KnowledgeService"]
  mcp["MCP STDIO"] --> ks
  ks --> pg
  agent --> ollama["Ollama llama3.2"]
```

- **REST** `GET /health`, `POST /ask` — LangGraph retrieves, grades, may rewrite **once**, generates a cited answer or refuses.
- **MCP** `search_knowledge`, `get_document_section`, `list_sources` — authorized **chunks**, no in-process LLM.
- Teams: `HR`, `FINANCE`, `ENGINEERING`. Sheet label `general` is Engineering.

## Prerequisites

- Docker Compose
- Ollama with `ollama pull llama3.2` (or `docker compose --profile ollama up -d ollama`)
- Python 3.12 for pytest and MCP on the host

## Docker (`docker compose up`)

```bash
cp .env.example .env
# set POSTGRES_PASSWORD; do not commit .env
docker compose up --build
```

This starts **Postgres**, **Adminer**, and the **API**. Ollama stays on the host unless you use `--profile ollama`. The API does **not** create tables or ingest on boot.

First-time (or empty volume):

```bash
docker compose run --rm api python -m app.database.init_db
docker compose run --rm api python -m app.ingestion.ingest
docker compose run --rm api python -m app.auth.seed
```

`seed` prints raw keys and, if the working directory is writable, writes gitignored `local/api-keys.txt`. From the host venv the same commands work against `DATABASE_URL` on `localhost:5432`.

| URL | What |
| --- | --- |
| http://127.0.0.1:8000/health | API health |
| http://127.0.0.1:8000/docs | OpenAPI |
| http://127.0.0.1:8080 | Adminer — system PostgreSQL, server `db`, credentials from `.env` |

```bash
docker compose logs -f api
docker compose down          # keeps volumes
docker compose down -v       # wipes Postgres and embedding cache
```

Ask (team is the Bearer key, never a `team` field):

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Authorization: Bearer PASTE_HR_RAW_KEY" \
  -H "Content-Type: application/json" \
  -d '{"question":"How many days of annual leave do employees get?"}'
```

Postman: import `postman/Secure_Knowledge_Assistant.postman_collection.json` plus gitignored `postman/local.postman_environment.json`.

Host API with Docker only for Postgres:

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
docker compose up -d db
python -m app.database.init_db
python -m app.ingestion.ingest
python -m app.auth.seed
uvicorn app.main:app --reload
```

## Retrieval and models

| | |
| --- | --- |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2`, **384** dimensions, HNSW cosine |
| Rank | Filter authorized current docs → 20 nearest → **BM25** on that set → **0.6 / 0.4** fusion → top **5** |
| Generate | Ollama **llama3.2**, temperature 0 (`POST /ask` only) |
| Chunks | Markdown headings; large sections split at 1000 chars with 150 overlap |

This is **hybrid ranking**, not a cross-encoder reranker.

## MCP

STDIO only. One `MCP_API_KEY` = one team for the process.

Inspector:

```bash
source .venv/bin/activate
export MCP_API_KEY="$(awk -F'\t' '$1=="hr_key"{print $3}' local/api-keys.txt)"
npx @modelcontextprotocol/inspector .venv/bin/python -m app.mcp.server
```

Cursor: copy [`mcp.cursor.example.json`](mcp.cursor.example.json) to `.cursor/mcp.json`. Use **absolute** `command` and `cwd` (not `/ABSOLUTE/PATH/TO/...`). Paste one raw key. Reload MCP, **new chat**. Switch department by changing the key and restarting.

## Tests

```bash
docker compose exec db psql -U knowledge -d postgres -c "CREATE DATABASE knowledge_test"
pytest -v
ruff check .
```

Tests use `knowledge_test`. Sheet Recall@k uses `knowledge_sheet_eval`. Default pytest mocks the LLM.

## Troubleshooting

- **Ollama from the API container:** use `host.docker.internal:11434`, not `localhost`.
- **Empty knowledge:** ingest is not automatic.
- **401 / MCP Invalid API key:** Bearer or `MCP_API_KEY` must be the **raw** seeded secret, hashed in `api_keys`.
- **Special characters in the DB password:** URL-encode them in host `DATABASE_URL`.

See [ARCHITECTURE.md](ARCHITECTURE.md) for modules and the data model.
