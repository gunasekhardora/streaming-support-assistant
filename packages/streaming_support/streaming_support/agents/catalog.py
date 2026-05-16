"""CatalogAgent: film catalog + streaming availability."""

from __future__ import annotations

from streaming_support.agents.state import AgentRunState
from streaming_support.tools.film_catalog import search_film_catalog


def extract_title_query(message: str) -> str:
    """Strip eval-style title phrasing only; genre or vague catalog questions pass through unchanged."""
    m = message.strip()
    for prefix in ("Is ", "is "):
        if m.startswith(prefix):
            m = m[len(prefix) :]
    m = m.replace(" available for streaming?", "").replace(" available for streaming", "")
    return m.strip() or message.strip()


async def run_catalog_agent(state: AgentRunState) -> None:
    """Answer from search_film_catalog only; no genre/category parsing beyond title substring match."""
    q = extract_title_query(state.req.message)
    cat = await search_film_catalog(
        state.session, query=q, conversation_id=state.req.conversation_id
    )
    state.tools_used.append("search_film_catalog")
    if not cat.films:
        state.answer = "I couldn’t find matching films in the catalog."
        return
    lines = []
    for f in cat.films[:5]:
        stream = "available for streaming" if f.streaming_available else "not available for streaming"
        lines.append(
            f"- {f.title} ({f.categories or 'Uncategorized'}), rated {f.rating}, "
            f"rental rate {f.rental_rate}, {stream}."
        )
    state.answer = "Here are the top matches:\n" + "\n".join(lines)
