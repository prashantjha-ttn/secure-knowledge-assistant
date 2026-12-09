Initialize the Secure Knowledge Assistant project.

Read AGENTS.md and all applicable Cursor rules.

Create the initial project structure according to the
agreed architecture.

Create:

- app/
- app/api/
- app/auth/
- app/ingestion/
- app/retrieval/
- app/agent/
- app/mcp/
- app/services/
- app/database/
- app/audit/
- tests/
- documents/
- evaluation/
- prompts/
- logs/

Create necessary __init__.py files.

Also create:

- requirements.txt
- .env.example
- .gitignore
- Dockerfile
- docker-compose.yml
- README.md

Requirements:

1. Use Python 3.12.
2. Use FastAPI as the application entry point.
3. Use PostgreSQL with pgvector.
4. Use Sentence Transformers for embeddings.
5. Use LangGraph for the agent.
6. Use FastMCP for MCP tools.
7. Use Ollama for local LLM inference.
8. Use environment-based configuration.
9. Keep the implementation minimal.
10. Do not create unnecessary abstractions.

Create a basic FastAPI health endpoint.

Do not implement the RAG pipeline, MCP tools,
or LangGraph yet.

Run the application and verify the health endpoint.

Report all created files and commands needed to run it.