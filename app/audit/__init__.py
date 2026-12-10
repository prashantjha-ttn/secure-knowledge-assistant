"""Audit logging for API and tool calls."""

from app.audit.logger import new_request_id, record_audit

__all__ = ["new_request_id", "record_audit"]
