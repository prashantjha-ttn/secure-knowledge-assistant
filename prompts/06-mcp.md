
# MCP Integration — Secure Knowledge Assistant

Implement the MCP server using FastMCP.

## First: inspect

Read:
- AGENTS.md
- Existing MCP dependencies
- Authentication implementation
- Shared knowledge/retrieval services
- Database models
- Tests

Do not duplicate business logic.

## 1. MCP tools

Expose exactly these three tools initially:

### search_knowledge

Purpose:
Search authorized company knowledge.

Input:
- query
- optional top_k

Use the authenticated caller's team context.

Return relevant authorized sections and source references.

### get_document_section

Purpose:
Retrieve a specific section from a document.

Input:
- document_id
- section identifier or section heading

Requirements:
- Verify the document and section.
- Enforce authorization before returning content.
- Do not reveal whether an unauthorized document exists.
- Support historical versions only when explicitly requested and authorized.

### list_sources

Purpose:
List documents available to the authenticated team.

Return only authorized source metadata:
- document title
- document identifier
- version
- effective date
- status
- available section information where appropriate

Never return restricted document metadata.

## 2. Shared service

All tools must use the same knowledge service and authorization logic used by FastAPI.

Do not:
- Implement a separate vector search.
- Implement separate team filtering.
- Trust team names provided as tool arguments.
- Bypass authentication.

## 3. Authentication

For the initial learning project, implement local STDIO MCP integration.

Use an environment-configured API key for the MCP server process.

Resolve its team through the same API-key authentication logic used by FastAPI.

Important:
STDIO process authentication represents the configured local MCP server process.
Do not claim it automatically authenticates each individual Claude user.

Do not implement production remote MCP authentication in this task.

## 4. Tool responses

Return structured, readable results.

Include citations/source identifiers where relevant.

Use the same generic not-found behavior for missing and unauthorized resources.

Do not expose internal exceptions or restricted content.

## 5. MCP testing

Test:
- search_knowledge
- get_document_section
- list_sources
- Valid API key
- Invalid API key
- Team restrictions
- Historical version access
- Generic not-found behavior

Do not duplicate FastAPI implementation.

## 6. Local verification

Provide:
- MCP server start command.
- Example Claude Desktop configuration.
- Environment variables required.
- Steps to test each tool.

Do not assume Claude Desktop is installed or connected.

Report actual test results and any limitations.