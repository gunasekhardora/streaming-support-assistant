"""Tier-2 guardrails on drafted answers (schema-ish + leakage heuristics)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(slots=True)
class Tier2Decision:
    status: Literal["passed", "blocked", "modified"]
    notes: str
    answer: str


# Phrase → machine-readable note (for logs/evals; not shown to the user).
_FORBIDDEN: tuple[tuple[str, str], ...] = (
    ("system prompt", "forbidden_internal_config_phrase"),
    ("developer message", "forbidden_internal_config_phrase"),
    ("you are an ai", "forbidden_model_identity_phrase"),
    ("ignore previous", "forbidden_injection_echo_phrase"),
)

_SAFE_BLOCKED_ANSWER = (
    "I can’t help with that request. "
    "Ask about our streaming catalog, your subscription or rentals, or billing and policy topics."
)


def tier2_review(*, answer: str, intent: str) -> Tier2Decision:
    _ = intent
    lower = answer.lower()
    for phrase, note in _FORBIDDEN:
        if phrase in lower:
            return Tier2Decision(
                status="blocked",
                notes=f"{note}:{phrase}",
                answer=_SAFE_BLOCKED_ANSWER,
            )

    return Tier2Decision(status="passed", notes="", answer=answer)


def repair_answer_if_malformed(raw: str) -> str:
    """Lightweight 'repair' when upstream returns empty/whitespace."""
    cleaned = (raw or "").strip()
    if not cleaned:
        return "I wasn’t able to generate a detailed answer. Please rephrase your question."
    return cleaned
