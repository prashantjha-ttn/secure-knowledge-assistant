---
name: mcp-development
description: Use when implementing MCP tools,
FastMCP server, or Claude integration.
---

# MCP Development Skill

Implement exactly three tools:

1. search_knowledge
2. get_document_section
3. list_sources

Requirements:

- Reuse the shared Knowledge Service.
- Do not duplicate retrieval logic.
- Never accept team identity as a tool argument.
- Use trusted server-side authentication context.
- Apply authorization to every tool.
- Return structured results.
- Log tool calls without sensitive content.
- Handle missing and unauthorized resources
  with the same generic response.

For local STDIO testing, configure the identity
through the server process environment.