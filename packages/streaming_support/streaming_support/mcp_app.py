"""MCP stdio server (``pagila-support-mcp``) exposing three DB-backed Pagila tools."""

from __future__ import annotations

import json
import sys

from streaming_support.config import get_settings
from streaming_support.db.session import create_engine_and_sessionmaker
from streaming_support.tools.film_catalog import search_film_catalog
from streaming_support.tools.rental_history import get_customer_rental_history
from streaming_support.tools.subscription import get_customer_streaming_subscription


def _configure_stdio() -> None:
    """Avoid stray prints breaking MCP stdio framing."""
    try:
        sys.stdout.reconfigure(line_buffering=True)  # type: ignore[attr-defined]
    except Exception:
        # Some platforms do not support stdout reconfigure; MCP can still run.
        return


def run_mcp() -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        # Only hit when the optional `mcp` extra is not installed.
        raise SystemExit(
            "The `mcp` package is required for pagila-support-mcp. "
            'Install with: pip install -e ".[mcp]"'
        ) from exc

    _configure_stdio()
    mcp = FastMCP("pagila-support-mcp")

    @mcp.tool(name="search_film_catalog", description="Pagila film search with streaming flag.")
    async def mcp_search_film_catalog(query: str) -> str:
        settings = get_settings()
        engine, factory = create_engine_and_sessionmaker(settings.database_url)
        try:
            async with factory() as session:
                res = await search_film_catalog(
                    session, query=query, conversation_id="mcp_stdio"
                )
            return json.dumps(res.model_dump(), default=str)
        finally:
            await engine.dispose()

    @mcp.tool(
        name="get_customer_rental_history",
        description=(
            "Recent Pagila rentals for customer_id (demo: use 1; not 0). "
            "Returns film titles ordered by rental_date descending."
        ),
    )
    async def mcp_get_customer_rental_history(customer_id: int) -> str:
        settings = get_settings()
        engine, factory = create_engine_and_sessionmaker(settings.database_url)
        try:
            async with factory() as session:
                res = await get_customer_rental_history(
                    session, customer_id=customer_id, conversation_id="mcp_stdio"
                )
            return json.dumps(res.model_dump(), default=str)
        finally:
            await engine.dispose()

    @mcp.tool(
        name="get_customer_streaming_subscription",
        description=(
            "Read streaming_subscription for customer_id (demo: use 1; not 0). "
            "Returns plan_name, status, renewal_date when seeded."
        ),
    )
    async def mcp_get_customer_streaming_subscription(customer_id: int) -> str:
        settings = get_settings()
        engine, factory = create_engine_and_sessionmaker(settings.database_url)
        try:
            async with factory() as session:
                res = await get_customer_streaming_subscription(
                    session, customer_id=customer_id, conversation_id="mcp_stdio"
                )
            return json.dumps(res.model_dump(), default=str)
        finally:
            await engine.dispose()

    mcp.run()


if __name__ == "__main__":
    run_mcp()
