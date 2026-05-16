"""Mutable state passed through specialist agents."""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.ext.asyncio import AsyncSession

from streaming_support.api.schemas import SupportTurnRequest
from streaming_support.orchestration.triage import TriageResult


@dataclass
class AgentRunState:
    session: AsyncSession
    req: SupportTurnRequest
    triage: TriageResult
    tools_used: list[str] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    answer: str = ""
    selected_agent: str = ""
