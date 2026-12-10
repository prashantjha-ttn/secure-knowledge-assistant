"""Shared pytest hooks. Sheet questions stay in tests/test_questions_all.md."""

from __future__ import annotations

import pytest


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip live LLM cases unless the run explicitly selects the live_llm marker."""
    markexpr = config.option.markexpr or ""
    if "live_llm" in markexpr and "not live_llm" not in markexpr:
        return
    skip_live = pytest.mark.skip(
        reason="live_llm skipped unless selected with pytest -m live_llm"
    )
    for item in items:
        if "live_llm" in item.keywords:
            item.add_marker(skip_live)
