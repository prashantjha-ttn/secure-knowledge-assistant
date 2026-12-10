# Secure Knowledge Assistant

Local learning project for a team-scoped knowledge assistant. FastAPI and MCP both call the same knowledge service. Markdown documents live in PostgreSQL with pgvector. Sentence Transformers create embeddings. Ollama runs on the **host** for LangGraph generation.

The HTTP API exposes `GET /health` and `POST /ask`. MCP tools run over STDIO, not HTTP.

## Prerequisites

- Docker and Docker Compose
- Ollama on the host with the model pulled (`ollama pull llama3.2` unless you change `OLLAMA_MODEL`)
- Python 3.12 for MCP, pytest, and optional host `uvicorn`

Source documents are Markdown files in `documents/`. The project does not parse PDF or DOCX files.

## Installation

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Change `POSTGRES_PASSWORD` in `.env` before using the database. Do not commit `.env`. If the password contains `@`, `#`, or `/`, URL-encode it in `DATABASE_URL` only (host processes). Keep `POSTGRES_PASSWORD` as the raw value for Compose.

## Database, ingestion, and API (Docker)

Postgres data is stored in the `pgdata` volume. The API does **not** create tables or ingest documents on startup.

```bash
docker compose up -d db
docker compose run --rm api python -m app.database.init_db
docker compose run --rm api python -m app.ingestion.ingest
docker compose up -d api
```

The first ingest downloads `sentence-transformers/all-MiniLM-L6-v2` into the `hf-cache` volume.

Demo keys are hashed into `api_keys` (`hr_key` → HR, `finance_key` → FINANCE, `general_key` → ENGINEERING). Raw values live only in gitignored `local/api-keys.txt` and `postman/local.postman_environment.json`. Do not commit them.

Health:

```bash
curl http://127.0.0.1:8000/health
```

Expected: `{"status":"ok"}`.

Ask (team comes from the key, not the body). Copy the HR raw key from `local/api-keys.txt`:

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Authorization: Bearer PASTE_HR_RAW_KEY" \
  -H "Content-Type: application/json" \
  -d '{"question":"How many days of annual leave do employees get?"}'
```

Postman: import `postman/Secure_Knowledge_Assistant.postman_collection.json` and `postman/local.postman_environment.json`, then select the **SKA Local** environment. Change the `question` field to try other sheet cases.

Logs and stop:

```bash
docker compose logs -f api
docker compose down
```

`docker compose down` keeps volumes. Add `-v` only if you intend to wipe Postgres and the embedding cache.

Adminer (optional): `docker compose up -d adminer` then http://127.0.0.1:8080 (server `db`, credentials from `.env`).

Ollama in Compose is optional and off by default (`docker compose --profile ollama up -d ollama`). The API still uses `http://host.docker.internal:11434` unless you change the compose file.

Host-only API (DB still in Docker):

```bash
docker compose up -d db
python -m app.database.init_db
python -m app.ingestion.ingest
uvicorn app.main:app --reload
```

OpenAPI docs: http://127.0.0.1:8000/docs.

## MCP

The STDIO server exposes `search_knowledge`, `get_document_section`, and `list_sources`. There is **no HTTP MCP endpoint**. Tools return **authorized search hits**, not a LangGraph answer. Cursor (or Inspector) is the LLM that reads those hits.

`MCP_API_KEY` is the **process identity**. One running MCP server is **one team**. Tools do not take a user or team argument. In a real deployment you bind a server to **one** department key (an HR laptop runs the HR key; Finance does not share that process). To act as another team, start another server (or restart) with a different key.

Use host `DATABASE_URL` (`localhost:5432`). Raw keys: `local/api-keys.txt`.

### MCP Inspector (switch users by restarting)

Always from the project directory, venv Python, and the **raw** key (not `hr_key` the id):

```bash
cd /Users/prashant.jha/Documents/Learning/secure-knowledge-assistant
source .venv/bin/activate
export DATABASE_URL  # already in .env
export MCP_API_KEY="$(awk -F'\t' '$1=="hr_key"{print $3}' local/api-keys.txt)"
npx @modelcontextprotocol/inspector .venv/bin/python -m app.mcp.server
```

In the UI, set the same env if the child process did not inherit it. Then execute:

1. `list_sources` — HR: 5 `all` + 3 HR, Leave **2.0** only.
2. `search_knowledge` `query=salary bands` — HR may see salary chunks; Finance must not.

Stop Inspector. Repeat with `finance_key` or `general_key` from the same file. Empty `MCP_API_KEY` or a key not in `api_keys` returns `{"error":"Invalid API key."}`.

### Cursor

Copy [`mcp.cursor.example.json`](mcp.cursor.example.json) to `.cursor/mcp.json` (gitignored). Use **absolute** paths. Paste **one** raw key into `MCP_API_KEY`. Reload MCP.

Realistic check in chat (HR config):

- “Call `list_sources`.” Expect handbook + HR policies, no Finance titles.
- “Search for Band C salary.” Expect HR salary sections.
- “Search for international meal allowance.” Expect **no** Finance expense policy; you may still see unrelated HR/`all` top-k chunks. That is retrieval, not `/ask` refusal.

To test Finance in Cursor, change `MCP_API_KEY` to the Finance raw key and reload MCP (or add a second server `ska-finance` with that key). Do not expect one Cursor MCP process to impersonate three departments.

Claude Desktop uses the same JSON shape (`command` / `args` / `cwd` / `env`).

## Tests

```bash
docker compose exec db psql -U knowledge -d postgres -c "CREATE DATABASE knowledge_test"
pytest -v
ruff check .
```

`CREATE DATABASE` is only needed once. Tests use `knowledge_test` (or `TEST_DATABASE_URL`). They do not write to the application database. Default pytest mocks the LLM. Sheet-driven ingest uses `knowledge_sheet_eval`. `pytest -m live_llm` is optional and currently skips unless those tests call Ollama.

## Architecture notes

`KnowledgeService` is the only search entry point. Team identity comes from the API key. Access filters run in SQL before content is returned. Restricted and missing lookups share the same message. The agent refuses with `I don't know based on the available documents.` when evidence is missing. Query rewrite happens at most once.

## Troubleshooting

- **Container cannot reach Ollama.** `localhost` inside the API container is not the host. Compose sets `OLLAMA_BASE_URL=http://host.docker.internal:11434`. Confirm `curl http://127.0.0.1:11434/api/tags` on the host and that the model is pulled.
- **API cannot reach Postgres.** Host processes use `localhost:5432`. The API service uses hostname `db`.
- **Empty answers / missing documents.** Ingest is not automatic. Run `docker compose run --rm api python -m app.ingestion.ingest`.
- **401 or MCP Invalid API key.** REST uses `Authorization: Bearer` with a raw key from `local/api-keys.txt`. MCP uses the same raw value in `MCP_API_KEY`. Empty env or a key that is not hashed in `api_keys` fails the same way.
- **Password with `@` in DATABASE_URL.** Encode the password in the URL for host tools; Compose interpolates `POSTGRES_PASSWORD` into the `db` hostname URL and special characters can break it.
- **Port 5432 already in use.** Stop a host Postgres or change the published port.
