"""Small LangGraph nodes for routing, retrieval, grading, and answering."""

import logging
from typing import Any

from langchain_core.runnables import RunnableConfig

from app.agent.llm import AgentLLM
from app.agent.state import HISTORICAL_PHRASES, REFUSAL_MESSAGE, AgentState
from app.retrieval.search import SearchResult
from app.services.knowledge import KnowledgeService

logger = logging.getLogger(__name__)


def route_question(state: AgentState) -> dict[str, Any]:
    """Set historical retrieval from explicit phrases in the original question."""
    text = state["question"].lower()
    include_historical = any(phrase in text for phrase in HISTORICAL_PHRASES)
    return {"include_historical": include_historical}


def retrieve(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    """Search using the trusted team context and authorized knowledge service."""
    knowledge, session, _llm = _deps(config)
    query = state.get("rewritten_question") or state["question"]
    results = knowledge.search(
        session,
        state["auth"],
        query,
        include_historical=state["include_historical"],
    )
    logger.info(
        "retrieve team=%s historical=%s hits=%s rewrite_count=%s",
        state["auth"].team,
        state["include_historical"],
        len(results),
        state["rewrite_count"],
    )
    return {"retrieved": results}


def grade(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    """Grade whether retrieved sections can support an answer."""
    if not state["retrieved"]:
        return {"relevant": False}
    _knowledge, _session, llm = _deps(config)
    relevant = llm.grade(state["question"], state["retrieved"])
    return {"relevant": relevant}


def rewrite_query(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    """Rewrite the search query once. Does not change auth or history flags."""
    _knowledge, _session, llm = _deps(config)
    rewritten = llm.rewrite(state["question"], state["retrieved"])
    return {
        "rewritten_question": rewritten,
        "rewrite_count": state["rewrite_count"] + 1,
    }


def generate(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
    """Generate an answer from retrieved evidence, or refuse."""
    if not state["relevant"] or not state["retrieved"]:
        return _refusal()
    _knowledge, _session, llm = _deps(config)
    output = llm.generate(
        state["question"],
        state["retrieved"],
        include_historical=state["include_historical"],
    )
    if output.refused:
        return _refusal()
    return {
        "answer": output.answer,
        "citations": list(output.citations),
        "refused": False,
    }


def validate_citations(state: AgentState) -> dict[str, Any]:
    """Drop citations that were not retrieved. Refuse if none remain."""
    if state["refused"]:
        return {}
    allowed = {_citation_key(section) for section in state["retrieved"]}
    valid = [
        citation
        for citation in state["citations"]
        if (citation.document_id, citation.heading_path) in allowed
    ]
    if not valid:
        logger.info("validate_citations team=%s outcome=refused", state["auth"].team)
        return _refusal()
    return {"citations": valid}


def should_rewrite(state: AgentState) -> str:
    """Rewrite only when evidence is insufficient and no rewrite has run yet."""
    if not state["relevant"] and state["rewrite_count"] == 0:
        return "rewrite"
    return "generate"


def _deps(config: RunnableConfig) -> tuple[KnowledgeService, Any, AgentLLM]:
    configurable = config.get("configurable") or {}
    return configurable["knowledge"], configurable["session"], configurable["llm"]


def _citation_key(section: SearchResult) -> tuple[str, str]:
    return (section.document_id, section.heading_path)


def _refusal() -> dict[str, Any]:
    return {
        "answer": REFUSAL_MESSAGE,
        "citations": [],
        "refused": True,
    }
