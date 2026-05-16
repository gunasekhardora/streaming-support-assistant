"""Mock human handoff ticket."""

from __future__ import annotations

import uuid

from streaming_support.tools.mcp_metadata import HandoffResult
from streaming_support.tools.tool_logging import with_tool_logging


@with_tool_logging("create_handoff_ticket")
async def create_handoff_ticket(
    *,
    summary: str,
    reason: str,
    conversation_id: str,
) -> HandoffResult:
    _ = (summary, reason)
    ticket_id = f"HND-{uuid.uuid4().hex[:10].upper()}"
    return HandoffResult(ticket_id=ticket_id, status="queued_for_human")
