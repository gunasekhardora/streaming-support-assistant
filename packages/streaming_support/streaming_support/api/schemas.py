"""Request/response contracts for POST /agent/respond."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SupportTurnRequest(BaseModel):
    customer_id: int | None = Field(default=None, description="Pagila customer_id when known.")
    conversation_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=4000)


class GuardrailResult(BaseModel):
    tier1: Literal["ok", "block", "escalate"] = "ok"
    tier1_code: str = "ok"
    tier2_status: Literal["passed", "blocked", "modified"] = "passed"
    tier2_notes: str = ""


class SupportTurnResponse(BaseModel):
    conversation_id: str
    intent: str
    selected_agent: str
    reason: str = Field(
        default="",
        description="Short routing rationale from triage or policy (TriageAgent).",
    )
    answer: str
    confidence: float = Field(ge=0.0, le=1.0)
    tools_used: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    next_action: str
    guardrail_result: GuardrailResult

    model_config = {"json_schema_extra": {"examples": [{}]}}


def error_response(
    *,
    conversation_id: str,
    intent: str,
    selected_agent: str,
    reason: str = "",
    answer: str,
    confidence: float,
    tools_used: list[str],
    citations: list[str],
    next_action: str,
    gr: GuardrailResult,
) -> SupportTurnResponse:
    return SupportTurnResponse(
        conversation_id=conversation_id,
        intent=intent,
        selected_agent=selected_agent,
        reason=reason,
        answer=answer,
        confidence=confidence,
        tools_used=tools_used,
        citations=citations,
        next_action=next_action,
        guardrail_result=gr,
    )
