"""Resolve the MCP process identity from the environment."""

from sqlalchemy.orm import Session

from app.auth.context import AuthContext
from app.auth.keys import AuthenticationError, authenticate_api_key
from app.config import get_settings


def authenticate_mcp_process(session: Session) -> AuthContext:
    """Authenticate the local STDIO process using MCP_API_KEY.

    This identifies the MCP server process, not each Claude Desktop user.
    """
    raw_key = get_settings().mcp_api_key
    if raw_key is None or not raw_key.strip():
        raise AuthenticationError("Invalid API key.")
    return authenticate_api_key(session, raw_key.strip())
