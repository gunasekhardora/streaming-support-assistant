"""HumanHandoffAgent: simulated escalation ticket."""

from __future__ import annotations

from streaming_support.agents.state import AgentRunState
from streaming_support.tools.handoff import create_handoff_ticket


async def run_human_handoff_agent(state: AgentRunState, *, reason: str) -> None:
    ticket = await create_handoff_ticket(
        summary=state.req.message,
        reason=reason,
        conversation_id=state.req.conversation_id,
    )
    state.tools_used.append("create_handoff_ticket")
    state.answer = f"I’ve opened a handoff ticket {ticket.ticket_id}. A human will follow up."
