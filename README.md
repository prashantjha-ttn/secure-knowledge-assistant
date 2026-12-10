# Secure Knowledge Assistant

Local learning project for a team-scoped knowledge assistant. FastAPI serves HTTP, and later MCP tools will call the same knowledge service. Markdown documents will live in PostgreSQL with pgvector. Sentence Transformers will create embeddings, and Ollama will run the local LLM through LangGraph.

The HTTP API exposes `GET /health` and `POST /ask`. Document storage is PostgreSQL with pgvector.

## Requirements

- Python 3.12
- PostgreSQL with pgvector
- Ollama when the agent is added

Source documents are Markdown files in `documents/`. The project does not parse PDF or DOCX files.

## Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Change `POSTGRES_PASSWORD` in `.env` before using the database. Do not commit `.env`.

## Run

```bash
uvicorn app.main:app --reload
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

Expected response:

```json
{"status":"ok"}
```

Ask a question with an API key. The team is taken from the key, not from the request body.

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"question":"What is the leave application process?"}'
```

OpenAPI docs are at http://127.0.0.1:8000/docs.

## Database

The manifest `document_id` is stored as `logical_document_id`, because one logical document can have several versions. Each version has its own `document_id`. Sections store 384-dimension embeddings for `all-MiniLM-L6-v2`. API keys are stored as hashes. Audit rows store a redacted query, not document content.

`init_db` creates the `vector` extension and the tables in the database named by `DATABASE_URL`.

```bash
docker compose up -d db
docker compose exec db psql -U knowledge -d postgres -c "CREATE DATABASE knowledge_test"
python -m app.database.init_db
```

`CREATE DATABASE` is only needed once. Tests use `knowledge_test`, or `TEST_DATABASE_URL` when that variable is set. They do not write to the application database.

Adminer is a web UI for this database:

```bash
docker compose up -d adminer
```

Open http://127.0.0.1:8080. Choose PostgreSQL, server `db`, and the user, password, and database from `.env`. Type the password as stored in `.env`. Inside Adminer, open `document_sections` to see the embeddings.

## Ingestion

```bash
python -m app.ingestion.ingest
```

The command reads `documents/manifest.json` and the Markdown files it names. Manifest fields are the document metadata. Re-running it updates sections whose text changed and leaves superseded versions in place. The first run downloads the local embedding model `sentence-transformers/all-MiniLM-L6-v2`.

## Retrieval

`KnowledgeService` is the only search entry point. It takes a trusted `AuthContext` whose team was resolved by the backend. The query string cannot set a team.

Access filters run in PostgreSQL before content is returned: the team must be in `allowed_teams`, confidentiality must match when it is set, and default search uses `current` versions. Restricted and missing section lookups return the same generic message.

## Agent

`ask(session, knowledge, auth, question)` runs the LangGraph workflow. It retrieves with the trusted team, rewrites the query at most once, cites only retrieved sections, and refuses with `I don't know based on the available documents.` when evidence is missing. It uses the local Ollama model in `OLLAMA_MODEL`.

## MCP

The STDIO server exposes `search_knowledge`, `get_document_section`, and `list_sources`. It uses the same knowledge service as FastAPI. `MCP_API_KEY` authenticates the **local MCP process**, not each Claude Desktop user.

```bash
export MCP_API_KEY=hr-local-key
python -m app.mcp.server
```

Example Claude Desktop config (`claude_desktop_config.json`). Adjust the Python path and project directory:

```json
{
  "mcpServers": {
    "secure-knowledge-assistant": {
      "command": "/ABSOLUTE/PATH/TO/.venv/bin/python",
      "args": ["-m", "app.mcp.server"],
      "cwd": "/ABSOLUTE/PATH/TO/secure-knowledge-assistant",
      "env": {
        "MCP_API_KEY": "hr-local-key"
      }
    }
  }
}
```

`DATABASE_URL` is read from `.env` in the project directory. Test tools with pytest (`tests/test_mcp.py`) if Claude Desktop is not installed.

## Tests

```bash
pytest -v
ruff check .
```

Default pytest mocks the LLM. Sheet-driven cases in `tests/test_sheet_cases.py` read `tests/test_questions_all.md` and ingest the real `documents/` corpus into `knowledge_sheet_eval` (created on first run). Recall@k uses the local embedding model.

Live Ollama scoring for questions 1–35 is optional:

```bash
pytest -m live_llm
```

## Docker

```bash
docker compose up --build
```

The API listens on port 8000. Postgres listens on port 5432. Ollama listens on port 11434. Model download steps will be added when the agent is implemented.
