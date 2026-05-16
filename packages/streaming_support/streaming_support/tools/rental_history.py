"""Postgres: recent rentals for a customer."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from streaming_support.tools.mcp_metadata import RentalHistoryResult, RentalRow
from streaming_support.tools.tool_logging import with_tool_logging


@with_tool_logging("get_customer_rental_history")
async def get_customer_rental_history(
    session: AsyncSession,
    *,
    customer_id: int,
    conversation_id: str,
    limit: int = 10,
) -> RentalHistoryResult:
    stmt = text(
        """
        SELECT r.rental_date::text AS rental_date, f.title
        FROM customer c
        INNER JOIN rental r ON c.customer_id = r.customer_id
        INNER JOIN inventory i ON r.inventory_id = i.inventory_id
        INNER JOIN film f ON i.film_id = f.film_id
        WHERE c.customer_id = :cid
        ORDER BY r.rental_date DESC NULLS LAST
        LIMIT :lim
        """
    )
    rows = (await session.execute(stmt, {"cid": customer_id, "lim": limit})).mappings().all()
    rentals = [
        RentalRow(rental_date=str(r["rental_date"]), title=str(r["title"])) for r in rows
    ]
    return RentalHistoryResult(rentals=rentals)
