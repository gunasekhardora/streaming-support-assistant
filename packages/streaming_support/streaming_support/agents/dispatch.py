"""Route triage output to specialist agent modules."""

from __future__ import annotations

from streaming_support.agents.catalog import run_catalog_agent
from streaming_support.agents.handoff import run_human_handoff_agent
from streaming_support.agents.knowledge import run_knowledge_agent
from streaming_support.agents.rental import run_rental_history_agent
from streaming_support.agents.state import AgentRunState
from streaming_support.agents.subscription import run_subscription_agent


async def dispatch_specialist(state: AgentRunState) -> None:
    agent = state.triage.selected_agent
    state.selected_agent = agent
    if agent == "CatalogAgent":
        await run_catalog_agent(state)
    elif agent == "SubscriptionAgent":
        await run_subscription_agent(state)
    elif agent == "RentalHistoryAgent":
        await run_rental_history_agent(state)
    elif agent == "KnowledgeAgent":
        await run_knowledge_agent(state)
    elif agent == "HumanHandoffAgent":
        await run_human_handoff_agent(state, reason="user_requested_human")
    else:
        await run_knowledge_agent(state)
        state.selected_agent = "KnowledgeAgent"
