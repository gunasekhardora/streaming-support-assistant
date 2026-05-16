"""Core asyncio DAG: tier1 → triage → specialist+tools → tier2/guardrails → response."""

from __future__ import annotations

import traceback

from sqlalchemy.ext.asyncio import AsyncSession

from streaming_support.agents.dispatch import dispatch_specialist
from streaming_support.agents.state import AgentRunState
from streaming_support.api.schemas import GuardrailResult, SupportTurnRequest, SupportTurnResponse
from streaming_support.config import Settings, get_settings
from streaming_support.guardrails.grounding import OUT_OF_SCOPE_ANSWER, enforce_answer_grounding
from streaming_support.guardrails.tier1 import Tier1Decision, tier1_evaluate
from streaming_support.guardrails.tier2 import Tier2Decision, repair_answer_if_malformed, tier2_review
from streaming_support.logging_utils import log_event
from streaming_support.orchestration.triage import TriageResult, normalize_triage, triage_route
from streaming_support.telemetry import otel_span
from streaming_support.tools import create_handoff_ticket

import logging

LOG = logging.getLogger("streaming_support.orchestration")

def _guardrail_from_tier1(t1: Tier1Decision) -> GuardrailResult:
    tier1_status = "ok" if t1.action == "allow" else ("block" if t1.action == "block" else "escalate")
    return GuardrailResult(tier1=tier1_status, tier1_code=t1.code)


def _tier1_reason(t1: Tier1Decision) -> str:
    if t1.code == "missing_customer_id":
        return "customer_id required for account-specific subscription or rental lookup"
    if t1.code == "prompt_injection":
        return "Blocked prompt injection or system prompt extraction request"
    if t1.code == "sensitive_mutation":
        return "Sensitive subscription change escalated to human handoff"
    return f"Tier-1 policy: {t1.code}"


def _tier1_block_response(req: SupportTurnRequest, gr: GuardrailResult, t1: Tier1Decision) -> SupportTurnResponse:
    log_event(LOG, "routing_tier1_block", conversation_id=req.conversation_id, code=t1.code)
    missing_customer = t1.code == "missing_customer_id"
    return SupportTurnResponse(
        conversation_id=req.conversation_id,
        intent="missing_customer_context" if missing_customer else "blocked",
        selected_agent="TriageAgent",
        reason=_tier1_reason(t1),
        answer=t1.user_message,
        confidence=0.95,
        tools_used=[],
        citations=[],
        next_action="provide_customer_id" if missing_customer else "none",
        guardrail_result=gr,
    )


async def _tier1_sensitive_mutation_response(
    req: SupportTurnRequest,
    gr: GuardrailResult,
    t1: Tier1Decision,
) -> SupportTurnResponse:
    ticket = await create_handoff_ticket(
        summary=req.message,
        reason="sensitive_mutation_request",
        conversation_id=req.conversation_id,
    )
    answer = (
        f"{t1.user_message} Ticket reference: {ticket.ticket_id}. "
        "A human will verify identity before any billing changes."
    )
    gr.tier2_status = "passed"
    return SupportTurnResponse(
        conversation_id=req.conversation_id,
        intent="sensitive_mutation",
        selected_agent="HumanHandoffAgent",
        reason=_tier1_reason(t1),
        answer=answer,
        confidence=0.9,
        tools_used=["create_handoff_ticket"],
        citations=[],
        next_action="human_followup",
        guardrail_result=gr,
    )


async def _resolve_triage(req: SupportTurnRequest, settings: Settings) -> TriageResult:
    try:
        triage = await triage_route(message=req.message, customer_id=req.customer_id, settings=settings)
    except Exception:
        log_event(
            LOG,
            "triage_error",
            conversation_id=req.conversation_id,
            error=traceback.format_exc(),
        )
        return normalize_triage(
            TriageResult(
                intent="knowledge_question",
                selected_agent="KnowledgeAgent",
                confidence=0.5,
                reason="Triage failed; KB fallback.",
            )
        )

    return normalize_triage(triage)


def _out_of_scope_response(
    req: SupportTurnRequest,
    gr: GuardrailResult,
    triage: TriageResult,
) -> SupportTurnResponse:
    log_event(LOG, "routing_out_of_scope", conversation_id=req.conversation_id)
    gr.tier2_status = "passed"
    return SupportTurnResponse(
        conversation_id=req.conversation_id,
        intent="out_of_scope",
        selected_agent="TriageAgent",
        reason=triage.reason,
        answer=OUT_OF_SCOPE_ANSWER,
        confidence=float(triage.confidence),
        tools_used=[],
        citations=[],
        next_action="none",
        guardrail_result=gr,
    )


def _apply_output_guardrails(
    *,
    state: AgentRunState,
    triage: TriageResult,
    gr: GuardrailResult,
) -> tuple[str, Tier2Decision]:
    answer = repair_answer_if_malformed(state.answer)
    answer, grounding_note = enforce_answer_grounding(
        answer=answer,
        tools_used=state.tools_used,
        citations=state.citations,
        intent=triage.intent,
    )
    t2 = tier2_review(answer=answer, intent=triage.intent)
    if grounding_note:
        t2 = Tier2Decision(status="modified", notes=grounding_note, answer=answer)
    gr.tier2_status = t2.status
    gr.tier2_notes = t2.notes
    return t2.answer, t2


async def _run_specialist_pipeline(
    session: AsyncSession,
    req: SupportTurnRequest,
    triage: TriageResult,
    gr: GuardrailResult,
) -> SupportTurnResponse:
    state = AgentRunState(session=session, req=req, triage=triage)

    try:
        await dispatch_specialist(state)
    except Exception as exc:
        # Specialist or DB tool failed: log and return a safe user-facing error response.
        log_event(
            LOG,
            "specialist_error",
            conversation_id=req.conversation_id,
            error=repr(exc),
            traceback=traceback.format_exc(),
        )
        return SupportTurnResponse(
            conversation_id=req.conversation_id,
            intent=triage.intent,
            selected_agent=state.selected_agent or triage.selected_agent,
            reason=triage.reason,
            answer="A database error occurred while fulfilling this request. Please try again shortly.",
            confidence=0.2,
            tools_used=state.tools_used,
            citations=state.citations,
            next_action="retry",
            guardrail_result=gr,
        )

    answer, t2 = _apply_output_guardrails(state=state, triage=triage, gr=gr)

    log_event(
        LOG,
        "guardrail_review",
        conversation_id=req.conversation_id,
        tier1=gr.tier1,
        tier1_code=gr.tier1_code,
        tier2_status=t2.status,
        tier2_notes=t2.notes,
        specialist=state.selected_agent,
    )
    log_event(
        LOG,
        "routing_complete",
        conversation_id=req.conversation_id,
        intent=triage.intent,
        tools_used=state.tools_used,
        guardrail_tier2=t2.status,
    )

    return SupportTurnResponse(
        conversation_id=req.conversation_id,
        intent=triage.intent,
        selected_agent=state.selected_agent,
        reason=triage.reason,
        answer=answer,
        confidence=float(triage.confidence),
        tools_used=state.tools_used,
        citations=state.citations,
        next_action="none",
        guardrail_result=gr,
    )


async def handle_agent_respond(
    session: AsyncSession,
    req: SupportTurnRequest,
    settings: Settings | None = None,
) -> SupportTurnResponse:
    settings = settings or get_settings()

    with otel_span("agent.respond", conversation_id=req.conversation_id):
        log_event(
            LOG,
            "routing_start",
            conversation_id=req.conversation_id,
            customer_id=req.customer_id,
        )

        t1 = tier1_evaluate(message=req.message, customer_id=req.customer_id)
        gr = _guardrail_from_tier1(t1)

        if t1.action == "block":
            return _tier1_block_response(req, gr, t1)
        if t1.action == "escalate" and t1.code == "sensitive_mutation":
            return await _tier1_sensitive_mutation_response(req, gr, t1)

        triage = await _resolve_triage(req, settings)
        log_event(
            LOG,
            "routing_triage",
            conversation_id=req.conversation_id,
            intent=triage.intent,
            agent=triage.selected_agent,
            confidence=triage.confidence,
            reason=triage.reason,
        )

        if triage.intent == "out_of_scope":
            return _out_of_scope_response(req, gr, triage)

        return await _run_specialist_pipeline(session, req, triage, gr)


def ensure_otel_configured() -> None:
    """Idempotent hook from FastAPI lifespan (safe if OTEL env unset)."""
    from streaming_support.telemetry import setup_otel

    setup_otel()
