"""Grounding policy: answers must come from tools/DB/KB, not general world knowledge."""

from __future__ import annotations

import re

# Shown when the question is outside streaming/rental support scope.
OUT_OF_SCOPE_ANSWER = (
    "I can only help with streaming availability, rentals, subscriptions, billing, and related "
    "account support. I don't have verified information for that question."
)

KB_NOT_FOUND_ANSWER = (
    "I couldn't find that in the support knowledge base. "
    "For topics outside streaming and rental support, I can't provide an answer here."
)

# Lightweight off-topic detector for mock triage (not exhaustive).
_OFF_TOPIC_PATTERNS = (
    r"\bcapital of\b",
    r"\bweather\b",
    r"\bwho (is|was|won)\b",
    r"\bwhen (was|did)\b.*\bborn\b",
    r"\bpresident of\b",
    r"\bpopulation of\b",
)

_DOMAIN_HINTS = (
    "stream",
    "rental",
    "rent",
    "subscription",
    "film",
    "movie",
    "catalog",
    "billing",
    "payment",
    "account",
    "handoff",
    "human",
    "alien",
    "dvd",
    "customer",
)


def is_likely_off_topic(message: str) -> bool:
    lower = message.lower()
    if any(h in lower for h in _DOMAIN_HINTS):
        return False
    return any(re.search(p, lower) for p in _OFF_TOPIC_PATTERNS)


def enforce_answer_grounding(
    *,
    answer: str,
    tools_used: list[str],
    citations: list[str],
    intent: str,
) -> tuple[str, str]:
    """Return (answer, grounding_note). Replaces ungrounded-looking answers when policy violated."""
    if citations:
        return answer, ""

    # Knowledge path with KB tool but no sources must use the not-found / out-of-scope wording.
    if "search_kb" in tools_used and intent == "knowledge_question":
        if "knowledge base" not in answer.lower() and "streaming and rental" not in answer.lower():
            return KB_NOT_FOUND_ANSWER, "grounding_kb_no_hits"
        return answer, ""

    if intent == "out_of_scope":
        return OUT_OF_SCOPE_ANSWER, "grounding_out_of_scope"

    # Heuristic: long factual-sounding answer with no tools is suspicious (future LLM synthesis guard).
    if not tools_used and len(answer) > 120 and "?" not in answer[-3:]:
        return OUT_OF_SCOPE_ANSWER, "grounding_no_tools"

    return answer, ""
