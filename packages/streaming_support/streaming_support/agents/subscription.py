"""SubscriptionAgent: streaming subscription reads."""

from __future__ import annotations

from streaming_support.agents.state import AgentRunState
from streaming_support.tools.subscription import get_customer_streaming_subscription


async def run_subscription_agent(state: AgentRunState) -> None:
    if state.req.customer_id is None:
        state.answer = "I need a customer_id to check subscription status."
        return
    sub = await get_customer_streaming_subscription(
        state.session,
        customer_id=state.req.customer_id,
        conversation_id=state.req.conversation_id,
    )
    state.tools_used.append("get_customer_streaming_subscription")
    if not sub.found:
        state.answer = f"No streaming subscription on file for customer {state.req.customer_id}."
        return
    renew = sub.renewal_date or "unknown"
    state.answer = (
        f"Plan: {sub.plan_name}; status: {sub.status}; renewal/end: {renew}; "
        f"auto_renew={sub.auto_renew}."
    )
