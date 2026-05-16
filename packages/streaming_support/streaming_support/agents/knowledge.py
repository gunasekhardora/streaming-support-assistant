"""KnowledgeAgent: KB search with citations."""

from __future__ import annotations

from streaming_support.agents.state import AgentRunState
from streaming_support.guardrails.grounding import KB_NOT_FOUND_ANSWER
from streaming_support.tools.kb import search_kb


async def run_knowledge_agent(state: AgentRunState) -> None:
    """General support via search_kb on the full user message; answers require KB hits and citations."""
    kb = await search_kb(query=state.req.message, conversation_id=state.req.conversation_id)
    state.tools_used.append("search_kb")
    if not kb.hits:
        state.answer = KB_NOT_FOUND_ANSWER
        return
    parts = []
    for h in kb.hits:
        state.citations.append(h.source)
        parts.append(f"{h.title} — {h.excerpt} (source: {h.source})")
    state.answer = "\n".join(parts)
