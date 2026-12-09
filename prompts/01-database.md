
# Database Setup — Secure Knowledge Assistant

Implement the database layer for the Secure Knowledge Assistant.

## First: inspect the project

Before making changes:
1. Read AGENTS.md and applicable .cursor/rules/.
2. Inspect requirements.txt and installed dependencies.
3. Inspect documents/manifest.json to understand the actual metadata structure.
4. Inspect the existing application structure.
5. Do not modify the source Markdown documents or manifest.

## Technology

Use:
- PostgreSQL
- pgvector
- SQLAlchemy
- psycopg
- Pydantic settings for configuration

Use the existing installed versions. Do not upgrade or replace dependencies unnecessarily.

## Database requirements

Create a simple database schema supporting:

### 1. Documents

Store:
- document_id: unique identifier for an individual document version
- logical_document_id: common identifier across versions
- title
- filename
- team/access scope
- confidentiality
- version
- effective_date
- status (current or superseded)
- created_at
- updated_at

Important:
A document can have multiple versions.
document_id must uniquely identify a version.
logical_document_id groups all versions of the same document.

Do not use document_id alone as the logical document identifier.

### 2. Document sections

Store:
- section_id
- document_id
- section_heading
- heading_path
- content
- embedding
- metadata
- created_at

Use pgvector for embeddings.

Use the correct embedding dimension for the selected local embedding model.
For all-MiniLM-L6-v2, the embedding dimension is 384.

### 3. API keys

Store:
- key_id
- key_hash
- team
- active/revoked status
- created_at
- revoked_at

Never store raw API keys.

### 4. Audit logs

Store:
- timestamp
- team
- operation/tool name
- query or a safely redacted query representation
- outcome
- request identifier

Never log raw API keys or restricted document content.

## Database implementation

1. Create SQLAlchemy models.
2. Create database connection/session management.
3. Add database initialization.
4. Enable the pgvector extension.
5. Add required indexes.
6. Add appropriate uniqueness constraints.
7. Add environment-based configuration.
8. Handle database connection failures clearly.

Avoid unnecessary repository abstractions or complex ORM patterns.

## Important access considerations

The database must support filtering by:
- Team/access scope
- Confidentiality
- Document status
- Document version

A document marked for all teams must be accessible to all configured demo teams.

A document restricted to HR or Finance must not be returned to other teams.

The backend, not the LLM, must enforce access.

## Testing

Add tests for:
- Database connection/configuration
- Document version uniqueness
- Multiple versions of the same logical document
- Section-to-document relationship
- API key hash storage
- Audit log creation

Use a separate test database or isolated test setup.

## Constraints

- Keep the implementation simple.
- Do not implement ingestion, retrieval, LangGraph, MCP or API endpoints yet.
- Do not add unnecessary migrations or infrastructure.
- Do not use paid services.

After implementation, report:
- Tables created
- Database schema
- Files changed
- Tests executed and results
- Commands to initialize the database
