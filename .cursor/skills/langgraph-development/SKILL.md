---
name: langgraph-development
description: Use when implementing the LangGraph
knowledge assistant workflow.
---

# LangGraph Development Skill

Build a small, explicit graph.

Required flow:

Question
-> Retrieve
-> Grade relevance
-> Rewrite once if required
-> Retrieve again
-> Generate answer
-> Validate citations
-> Answer or refuse

Requirements:

- Use a typed state.
- Keep nodes small and independent.
- Use conditional edges.
- Track rewrite_count.
- Never rewrite more than once.
- Pass trusted authentication context
  through the workflow.
- Never allow the LLM to change permissions.
- Return structured answers and citations.
- Refuse when evidence is insufficient.