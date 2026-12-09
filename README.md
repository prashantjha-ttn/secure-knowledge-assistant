# Secure Knowledge Assistant

Local learning project for a team-scoped knowledge assistant. FastAPI serves HTTP, and later MCP tools will call the same knowledge service. Markdown documents will live in PostgreSQL with pgvector. Sentence Transformers will create embeddings, and Ollama will run the local LLM through LangGraph.

The HTTP API currently exposes `GET /health`. Document storage is PostgreSQL with pgvector.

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

## Database

The manifest `document_id` is stored as `logical_document_id`, because one logical document can have several versions. Each version has its own `document_id`. Sections store 384-dimension embeddings for `all-MiniLM-L6-v2`. API keys are stored as hashes. Audit rows store a redacted query, not document content.

`init_db` creates the `vector` extension and the tables in the database named by `DATABASE_URL`.

```bash
docker compose up -d db
docker compose exec db psql -U knowledge -d postgres -c "CREATE DATABASE knowledge_test"
python -m app.database.init_db
```

`CREATE DATABASE` is only needed once. Tests use `knowledge_test`, or `TEST_DATABASE_URL` when that variable is set. They do not write to the application database.

## Tests

```bash
pytest
```

## Docker

```bash
docker compose up --build
```

The API listens on port 8000. Postgres listens on port 5432. Ollama listens on port 11434. Model download steps will be added when the agent is implemented.
