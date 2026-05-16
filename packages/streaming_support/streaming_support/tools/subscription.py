"""Postgres: fictional streaming subscription row."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from streaming_support.tools.mcp_metadata import SubscriptionLookupResult
from streaming_support.tools.tool_logging import with_tool_logging


@with_tool_logging("get_customer_streaming_subscription")
async def get_customer_streaming_subscription(
    session: AsyncSession,
    *,
    customer_id: int,
    conversation_id: str,
) -> SubscriptionLookupResult:
    stmt = text(
        """
        SELECT customer_id, plan_name, status, end_date, auto_renew
        FROM streaming_subscription
        WHERE customer_id = :cid
        ORDER BY id DESC
        LIMIT 1
        """
    )
    row = (await session.execute(stmt, {"cid": customer_id})).mappings().first()
    if row is None:
        return SubscriptionLookupResult(found=False, customer_id=customer_id)
    end = row["end_date"]
    renewal = end.isoformat() if end is not None else None
    return SubscriptionLookupResult(
        found=True,
        customer_id=int(row["customer_id"]),
        plan_name=str(row["plan_name"]),
        status=str(row["status"]),
        renewal_date=renewal,
        auto_renew=bool(row["auto_renew"]),
    )
