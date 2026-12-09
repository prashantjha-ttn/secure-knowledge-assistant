"""Shared knowledge service used by the API and MCP."""

from app.services.knowledge import KnowledgeService, SectionLookup, SourceRecord

__all__ = ["KnowledgeService", "SectionLookup", "SourceRecord"]
