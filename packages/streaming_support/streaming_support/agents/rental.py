"""RentalHistoryAgent: recent rentals summary."""

from __future__ import annotations

from streaming_support.agents.state import AgentRunState
from streaming_support.tools.rental_history import get_customer_rental_history


async def run_rental_history_agent(state: AgentRunState) -> None:
    if state.req.customer_id is None:
        state.answer = "I need a customer_id to summarize rental history."
        return
    hist = await get_customer_rental_history(
        state.session,
        customer_id=state.req.customer_id,
        conversation_id=state.req.conversation_id,
    )
    state.tools_used.append("get_customer_rental_history")
    if not hist.rentals:
        state.answer = "No recent rentals found."
        return
    lines = [f"- {r.rental_date}: {r.title}" for r in hist.rentals]
    state.answer = "Recent rentals:\n" + "\n".join(lines)
