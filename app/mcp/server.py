"""STDIO FastMCP server for local Claude Desktop integration."""

import logging

from fastmcp import FastMCP

from app.api.deps import get_knowledge_service
from app.auth.keys import AuthenticationError
from app.config import get_settings
from app.database.session import session_scope
from app.mcp.context import authenticate_mcp_process
from app.mcp.tools import get_document_section, list_sources, search_knowledge

logger = logging.getLogger(__name__)

mcp = FastMCP("Secure Knowledge Assistant")


@mcp.tool(name="search_knowledge")
def search_knowledge_tool(
    query: str,
    top_k: int | None = None,
    include_historical: bool = False,
) -> dict[str, object]:
    """Search company knowledge the MCP process is authorized to read."""
    return _run(
        lambda session, knowledge, auth: search_knowledge(
            session,
            knowledge,
            auth,
            query,
            top_k=top_k,
            include_historical=include_historical,
        )
    )


@mcp.tool(name="get_document_section")
def get_document_section_tool(
    document_id: str,
    section_id: str | None = None,
    section_heading: str | None = None,
    include_historical: bool = False,
) -> dict[str, object]:
    """Return one document section if the MCP process is authorized."""
    return _run(
        lambda session, knowledge, auth: get_document_section(
            session,
            knowledge,
            auth,
            document_id,
            section_id=section_id,
            section_heading=section_heading,
            include_historical=include_historical,
        )
    )


@mcp.tool(name="list_sources")
def list_sources_tool(include_historical: bool = False) -> dict[str, object]:
    """List documents available to the MCP process team."""
    return _run(
        lambda session, knowledge, auth: list_sources(
            session, knowledge, auth, include_historical=include_historical
        )
    )


def _run(operation):
    try:
        with session_scope() as session:
            auth = authenticate_mcp_process(session)
            knowledge = get_knowledge_service()
            return operation(session, knowledge, auth)
    except AuthenticationError:
        logger.info("mcp authentication failed")
        return {"error": "Invalid API key."}


def main() -> None:
    """Start the STDIO MCP server for the local process identity."""
    settings = get_settings()
    logging.basicConfig(level=getattr(logging, settings.log_level.upper(), logging.INFO))
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
