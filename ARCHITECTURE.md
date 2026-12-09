# Architecture

Secure Knowledge Assistant is a modular monolith. The REST API and MCP server call the same knowledge service. Authentication and authorization stay outside LLM prompts.

## Modules

| Module | Responsibility |
| --- | --- |
| `app/api` | FastAPI routes and request schemas |
| `app/auth` | API key validation and team resolution from the key |
| `app/database` | SQLAlchemy models, pgvector storage, repositories |
| `app/ingestion` | Markdown loading, chunking, and embeddings |
| `app/retrieval` | Vector search with access filters applied first |
| `app/services` | Shared knowledge operations used by API and MCP |
| `app/agent` | LangGraph question-answering workflow |
| `app/mcp` | Thin FastMCP tools |
| `app/audit` | Call logging without raw keys or document content |

## Runtime

- Python 3.12
- FastAPI for HTTP
- PostgreSQL with pgvector
- Sentence Transformers for embeddings
- LangGraph with Ollama for local generation
- FastMCP for tool access
- Configuration from environment variables

Source documents are Markdown files. Ingestion reads `.md` directly. PDF and DOCX parsing are out of scope, and `pymupdf`, `python-docx`, and `python-multipart` are not dependencies.

Business logic does not live in route handlers. The current implementation exposes only `GET /health`. Retrieval, the agent, and MCP tools are not implemented yet.
