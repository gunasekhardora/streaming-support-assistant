"""Typed tools + MCP-ready metadata."""

from streaming_support.tools.handoff import create_handoff_ticket
from streaming_support.tools.kb import search_kb
from streaming_support.tools.mcp_metadata import ALL_TOOL_SPECS
from streaming_support.tools.rental_history import get_customer_rental_history
from streaming_support.tools.subscription import get_customer_streaming_subscription
from streaming_support.tools.film_catalog import search_film_catalog

__all__ = [
    "ALL_TOOL_SPECS",
    "create_handoff_ticket",
    "get_customer_rental_history",
    "get_customer_streaming_subscription",
    "search_film_catalog",
    "search_kb",
]
