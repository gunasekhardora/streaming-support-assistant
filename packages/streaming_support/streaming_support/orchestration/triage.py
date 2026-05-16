"""Triage: intent + specialist selection (mock or LLM) for streaming/rental support."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from streaming_support.config import Settings
from streaming_support.guardrails.grounding import is_likely_off_topic
from streaming_support.llm.client import LLMClient

# Routing intents (catalog, subscription, rentals, KB, handoff, off-topic).
TriageIntent = Literal[
    "catalog_search",
    "subscription_question",
    "rental_history",
    "knowledge_question",
    "human_handoff",
    "out_of_scope",
]

# Specialists the LLM may select (TriageAgent is applied by normalize_triage for out_of_scope).
TriageAgentName = Literal[
    "CatalogAgent",
    "SubscriptionAgent",
    "RentalHistoryAgent",
    "KnowledgeAgent",
    "HumanHandoffAgent",
]

LOW_CONFIDENCE_THRESHOLD = 0.55

_INTENT_TO_AGENT: dict[str, str] = {
    "catalog_search": "CatalogAgent",
    "subscription_question": "SubscriptionAgent",
    "rental_history": "RentalHistoryAgent",
    "knowledge_question": "KnowledgeAgent",
    "human_handoff": "HumanHandoffAgent",
    "out_of_scope": "TriageAgent",
}


class TriageResult(BaseModel):
    intent: str
    selected_agent: str
    confidence: float
    reason: str = Field(default="")


class TriageLLMOutput(BaseModel):
    """Strict schema for live triage (OpenAI structured outputs + Pydantic)."""

    model_config = ConfigDict(extra="forbid")

    intent: TriageIntent
    selected_agent: TriageAgentName
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(min_length=0, max_length=500)


_TRIAGE_SYSTEM = (
    "You are a triage router for a fictional streaming/rental SUPPORT assistant. "
    "Return routing metadata only; do not answer the user or invent facts.\n"
    "Map each message to one intent and the matching specialist agent:\n"
    "- catalog_search → CatalogAgent (films, catalog, streaming availability)\n"
    "- subscription_question → SubscriptionAgent (subscription status/plan/active; not payment how-to)\n"
    "- rental_history → RentalHistoryAgent (past rentals)\n"
    "- knowledge_question → KnowledgeAgent (general support: policies, payment how-to, billing, refunds)\n"
    "- human_handoff → HumanHandoffAgent (user wants a person)\n"
    "- out_of_scope → KnowledgeAgent in JSON only; orchestrator handles refusal (unrelated trivia/topics)\n"
    "When in-scope but uncertain, use knowledge_question + KnowledgeAgent."
)


def normalize_triage(triage: TriageResult) -> TriageResult:
    """Enforce canonical intent→agent mapping and low-confidence KB fallback."""
    agent = _INTENT_TO_AGENT.get(triage.intent)
    if agent is not None:
        triage = triage.model_copy(update={"selected_agent": agent})

    if triage.intent in {"human_handoff", "out_of_scope"}:
        return triage

    if triage.confidence < LOW_CONFIDENCE_THRESHOLD:
        return TriageResult(
            intent="knowledge_question",
            selected_agent="KnowledgeAgent",
            confidence=max(triage.confidence, LOW_CONFIDENCE_THRESHOLD),
            reason=triage.reason + " | low-confidence fallback to KnowledgeAgent",
        )
    return triage


def mock_triage(*, message: str, customer_id: int | None) -> TriageResult:
    m = message.lower().strip()

    if is_likely_off_topic(message):
        return normalize_triage(
            TriageResult(
                intent="out_of_scope",
                selected_agent="TriageAgent",
                confidence=0.9,
                reason="Question is outside streaming/rental support scope.",
            )
        )

    if re.search(r"\bhuman\b|agent\b|representative\b|person\b|\bconnect me\b", m):
        return normalize_triage(
            TriageResult(
                intent="human_handoff",
                selected_agent="HumanHandoffAgent",
                confidence=0.92,
                reason="User requested human support.",
            )
        )
    if "subscription" in m and "active" in m:
        return normalize_triage(
            TriageResult(
                intent="subscription_question",
                selected_agent="SubscriptionAgent",
                confidence=0.84,
                reason="Subscription status question.",
            )
        )
    if "rented" in m or "rental history" in m or "rentals" in m:
        return normalize_triage(
            TriageResult(
                intent="rental_history",
                selected_agent="RentalHistoryAgent",
                confidence=0.86,
                reason="User asked about past rentals.",
            )
        )
    if "alien" in m or "catalog" in m or ("streaming" in m and "subscription" not in m) or "film" in m or (
        "movies" in m and "rented" not in m and "rental history" not in m
    ):
        return normalize_triage(
            TriageResult(
                intent="catalog_search",
                selected_agent="CatalogAgent",
                confidence=0.88,
                reason="Question targets film catalog / streaming availability.",
            )
        )
    if "payment" in m or "billing" in m or "invoice" in m or "refund" in m:
        return normalize_triage(
            TriageResult(
                intent="knowledge_question",
                selected_agent="KnowledgeAgent",
                confidence=0.8,
                reason="General support / policy question likely in KB.",
            )
        )
    if customer_id is None:
        return normalize_triage(
            TriageResult(
                intent="knowledge_question",
                selected_agent="KnowledgeAgent",
                confidence=0.55,
                reason="Low specificity without customer context — KB fallback.",
            )
        )
    return normalize_triage(
        TriageResult(
            intent="knowledge_question",
            selected_agent="KnowledgeAgent",
            confidence=0.62,
            reason="Default general-support KB routing.",
        )
    )


async def triage_route(
    *,
    message: str,
    customer_id: int | None,
    settings: Settings,
) -> TriageResult:
    if settings.mock_llm or not settings.openai_api_key:
        return mock_triage(message=message, customer_id=customer_id)

    client = LLMClient(settings)
    llm_out = await client.complete_structured(
        system=_TRIAGE_SYSTEM,
        user=f"customer_id={customer_id}\nmessage={message}",
        output_model=TriageLLMOutput,
        schema_name="triage_result",
    )
    raw = TriageResult.model_validate(llm_out.model_dump())
    return normalize_triage(raw)
