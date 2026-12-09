
# Docker and Final Integration — Secure Knowledge Assistant

Prepare the complete application for local Docker-based execution.

## First: inspect

Read:
- AGENTS.md
- requirements.txt
- Application entry point
- Database configuration
- PostgreSQL/pgvector setup
- FastAPI implementation
- MCP implementation
- Environment configuration
- Existing Dockerfile and docker-compose.yml
- README.md

Do not rebuild working components unnecessarily.

## 1. Dockerfile

Create or update a simple Dockerfile.

Requirements:
- Use a suitable Python 3.12 base image.
- Install dependencies from requirements.txt.
- Run the FastAPI application.
- Avoid copying unnecessary files.
- Do not include .env, secrets, local logs or sensitive source documents unnecessarily.
- Use an appropriate non-root application user where practical.

## 2. Docker Compose

Configure the local services:

1. PostgreSQL with pgvector.
2. FastAPI application.
3. Ollama only if running it inside Docker is practical.

For the learning project, Ollama may remain installed and running on the host machine.

If using host Ollama:
- Configure the application with the correct host-accessible Ollama URL.
- Do not assume localhost inside a container refers to the host.

Use health checks and appropriate service dependencies.

Persist PostgreSQL data using a Docker volume.

## 3. Environment configuration

Provide .env.example.

Include configuration for:
- Database connection
- API configuration
- Local embedding model
- Ollama URL
- LLM model name
- Logging level

Do not commit actual secrets.

## 4. Startup behavior

Provide clear commands to:

- Start PostgreSQL.
- Initialize database schema.
- Ingest documents.
- Start the API.
- Check application health.
- View logs.
- Stop containers.

Do not silently run ingestion on every API startup.

Avoid unnecessary automatic initialization behavior.

## 5. MCP

Explain how to run the MCP server locally.

If MCP uses STDIO, document that it is launched separately by the MCP client.

Do not expose a fake HTTP MCP endpoint.

## 6. Data and security

Ensure:
- .env is excluded from Git.
- Raw API keys are not included in images.
- Restricted documents are not unnecessarily copied into public image layers.
- Database credentials are not hardcoded.
- Persistent data is stored in volumes.

## 7. End-to-end verification

Verify the complete local flow:

Markdown documents
  -> Ingestion
  -> PostgreSQL + pgvector
  -> Secure retrieval
  -> LangGraph
  -> FastAPI / MCP
  -> Answer with citations

Verify at least:
- One successful question.
- One unsupported question.
- One authorized team-specific question.
- One unauthorized access attempt.

Use real test results. Do not claim success if a component was not tested.

## 8. Documentation

Update README.md with:
- Prerequisites
- Installation
- Environment setup
- Database startup
- Ingestion
- API startup
- MCP setup
- Test commands
- Troubleshooting

Keep documentation concise and practical.

Report all final Docker commands, test results and limitations.