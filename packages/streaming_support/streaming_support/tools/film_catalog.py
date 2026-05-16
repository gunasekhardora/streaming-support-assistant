"""Postgres: film catalog search (Pagila + migration column)."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from streaming_support.tools.mcp_metadata import FilmCatalogResult, FilmCatalogRow
from streaming_support.tools.tool_logging import with_tool_logging


@with_tool_logging("search_film_catalog")
async def search_film_catalog(
    session: AsyncSession,
    *,
    query: str,
    conversation_id: str,
) -> FilmCatalogResult:
    """Match film title with ILIKE only (not category/genre); e.g. 'horror films' usually returns no rows."""
    q = query.strip()
    stmt = text(
        """
        SELECT f.film_id,
               f.title,
               COALESCE(string_agg(c.name, ', ' ORDER BY c.name), '') AS categories,
               f.rating::text AS rating,
               f.rental_rate::float AS rental_rate,
               f.streaming_available
        FROM film f
        LEFT JOIN film_category fc ON f.film_id = fc.film_id
        LEFT JOIN category c ON fc.category_id = c.category_id
        WHERE f.title ILIKE :needle
        GROUP BY f.film_id, f.title, f.rating, f.rental_rate, f.streaming_available
        ORDER BY f.title
        LIMIT 20
        """
    )
    needle = f"%{q}%"
    rows = (await session.execute(stmt, {"needle": needle})).mappings().all()
    films = [
        FilmCatalogRow(
            film_id=int(r["film_id"]),
            title=str(r["title"]),
            categories=str(r["categories"] or ""),
            rating=r["rating"],
            rental_rate=float(r["rental_rate"]),
            streaming_available=bool(r["streaming_available"]),
        )
        for r in rows
    ]
    return FilmCatalogResult(films=films)
