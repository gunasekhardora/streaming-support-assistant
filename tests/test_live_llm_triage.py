"""Optional live OpenAI triage smoke test — skipped without API key.

Run explicitly (from repo root)::

    set MOCK_LLM=
    set OPENAI_API_KEY=sk-...
    pytest tests/test_live_llm_triage.py -q
"""

from __future__ import annotations

import os

import pytest

from streaming_support.config import Settings
from streaming_support.orchestration.triage import triage_route


@pytest.mark.skipif(
    not os.environ.get("OPENAI_API_KEY") or os.environ.get("MOCK_LLM", "").lower() in ("1", "true", "yes"),
    reason="Set OPENAI_API_KEY and unset MOCK_LLM for live triage test",
)
@pytest.mark.asyncio
async def test_live_triage_off_topic() -> None:
    settings = Settings(
        DATABASE_URL=os.environ.get(
            "DATABASE_URL", "postgresql+asyncpg://pagila:pagila@127.0.0.1:5432/pagila"
        ),
        OPENAI_API_KEY=os.environ["OPENAI_API_KEY"],
        MOCK_LLM=False,
    )
    triage = await triage_route(
        message="What is the capital of India?",
        customer_id=1,
        settings=settings,
    )
    assert triage.intent == "out_of_scope"
    assert triage.selected_agent == "TriageAgent"
