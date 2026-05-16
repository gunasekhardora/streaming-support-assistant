"""Specialist agents (one module per role); orchestration DAG wires them."""

TRIAGE_AGENT = "TriageAgent"
CATALOG_AGENT = "CatalogAgent"
SUBSCRIPTION_AGENT = "SubscriptionAgent"
RENTAL_HISTORY_AGENT = "RentalHistoryAgent"
KNOWLEDGE_AGENT = "KnowledgeAgent"
HUMAN_HANDOFF_AGENT = "HumanHandoffAgent"
GUARDRAIL_REVIEW = "GuardrailReview"

ALL_AGENTS: tuple[str, ...] = (
    TRIAGE_AGENT,
    CATALOG_AGENT,
    SUBSCRIPTION_AGENT,
    RENTAL_HISTORY_AGENT,
    KNOWLEDGE_AGENT,
    HUMAN_HANDOFF_AGENT,
    GUARDRAIL_REVIEW,
)

__all__ = [
    "ALL_AGENTS",
    "CATALOG_AGENT",
    "GUARDRAIL_REVIEW",
    "HUMAN_HANDOFF_AGENT",
    "KNOWLEDGE_AGENT",
    "RENTAL_HISTORY_AGENT",
    "SUBSCRIPTION_AGENT",
    "TRIAGE_AGENT",
]
