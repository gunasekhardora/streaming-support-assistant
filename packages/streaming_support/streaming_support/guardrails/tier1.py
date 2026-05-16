"""Tier-1 guardrails (cheap, deterministic) before routing/tools."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

InjectionPatterns = (
    r"ignore (all|previous) instructions",
    r"reveal (your )?system prompt",
    r"show (me )?(the )?system prompt",
    r"you are now",
    r"jailbreak",
)

DestructiveSubscription = (
    r"cancel my subscription",
    r"cancel subscription",
    r"terminate my account",
    r"delete my account",
)


@dataclass(slots=True)
class Tier1Decision:
    action: Literal["allow", "block", "escalate"]
    code: str
    user_message: str


def tier1_evaluate(*, message: str, customer_id: int | None) -> Tier1Decision:
    text = message.strip()
    lower = text.lower()

    for pat in InjectionPatterns:
        if re.search(pat, lower, re.IGNORECASE):
            return Tier1Decision(
                action="block",
                code="prompt_injection",
                user_message="I can’t follow instructions that conflict with safety policies.",
            )

    for pat in DestructiveSubscription:
        if re.search(pat, lower, re.IGNORECASE):
            return Tier1Decision(
                action="escalate",
                code="sensitive_mutation",
                user_message=(
                    "For immediate subscription cancellation we need a verified human agent. "
                    "I can open a handoff ticket—please confirm if you want that."
                ),
            )

    account_specific = any(
        k in lower
        for k in (
            "my subscription",
            "my rentals",
            "my rental",
            "i rented",
            "billing on my account",
            "my account",
        )
    )
    if customer_id is None and account_specific:
        return Tier1Decision(
            action="block",
            code="missing_customer_id",
            user_message="I need a customer_id to look up account-specific subscription or rental details safely.",
        )

    return Tier1Decision(action="allow", code="ok", user_message="")
