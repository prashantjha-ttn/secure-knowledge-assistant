"""Compile and run the knowledge assistant graph."""

import logging

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from app.agent.llm import AgentLLM, build_llm
from app.agent.nodes import (
    generate,
    grade,
    retrieve,
    rewrite_query,
    route_question,
    should_rewrite,
    validate_citations,
)
from app.agent.state import AgentResult, AgentState, Citation
from app.auth.context import AuthContext
from app.services.knowledge import KnowledgeService

logger = logging.getLogger(__name__)


def build_graph():
    """Build the question-answering graph with a single rewrite cycle."""
    graph = StateGraph(AgentState)
    graph.add_node("route_question", route_question)
    graph.add_node("retrieve", retrieve)
    graph.add_node("grade", grade)
    graph.add_node("rewrite_query", rewrite_query)
    graph.add_node("generate", generate)
    graph.add_node("validate_citations", validate_citations)
    graph.add_edge(START, "route_question")
    graph.add_edge("route_question", "retrieve")
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges(
        "grade",
        should_rewrite,
        {"rewrite": "rewrite_query", "generate": "generate"},
    )
    graph.add_edge("rewrite_query", "retrieve")
    graph.add_edge("generate", "validate_citations")
    graph.add_edge("validate_citations", END)
    return graph.compile()


def ask(
    session: Session,
    knowledge: KnowledgeService,
    auth: AuthContext,
    question: str,
    llm: AgentLLM | None = None,
) -> AgentResult:
    """Run the graph for one question using a trusted team context."""
    compiled = build_graph()
    final = compiled.invoke(
        {
            "question": question,
            "rewritten_question": None,
            "auth": auth,
            "include_historical": False,
            "retrieved": [],
            "relevant": False,
            "rewrite_count": 0,
            "answer": "",
            "citations": [],
            "refused": False,
        },
        config={
            "configurable": {
                "session": session,
                "knowledge": knowledge,
                "llm": llm or build_llm(),
            }
        },
    )
    result = AgentResult(
        answer=final["answer"],
        citations=list(final["citations"]),
        refused=final["refused"],
        sources=list(final["retrieved"]),
    )
    logger.info(
        "ask team=%s refused=%s rewrite_count=%s citations=%s",
        auth.team,
        result.refused,
        final["rewrite_count"],
        len(result.citations),
    )
    return result


def citation_from_section(section) -> Citation:
    """Build a citation from a retrieved section."""
    return Citation(
        document_id=section.document_id,
        title=section.title,
        version=section.version,
        section_heading=section.section_heading,
        heading_path=section.heading_path,
    )
