"""MCP-ready metadata for every tool (name, schemas, errors, auth, ownership)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class ToolMcpSpec(BaseModel):
    """Cross-process tool contract with MCP-oriented metadata."""

    name: str
    description: str
    input_schema: dict
    output_schema: dict
    error_behavior: str
    auth_requirement: str = (
        "Database credentials via environment for DB tools; no end-user OAuth in this deployment."
    )
    ownership_boundary: str


def _spec(
    *,
    name: str,
    description: str,
    input_model: type[BaseModel],
    output_model: type[BaseModel],
    error_behavior: str,
    ownership_boundary: str,
) -> ToolMcpSpec:
    return ToolMcpSpec(
        name=name,
        description=description,
        input_schema=input_model.model_json_schema(),
        output_schema=output_model.model_json_schema(),
        error_behavior=error_behavior,
        ownership_boundary=ownership_boundary,
    )


class FilmCatalogQuery(BaseModel):
    query: str = Field(..., min_length=1, max_length=200)


class FilmCatalogRow(BaseModel):
    film_id: int
    title: str
    categories: str
    rating: str | None
    rental_rate: float
    streaming_available: bool


class FilmCatalogResult(BaseModel):
    films: list[FilmCatalogRow]


class SubscriptionQuery(BaseModel):
    customer_id: int = Field(..., ge=1)


class SubscriptionLookupResult(BaseModel):
    found: bool
    customer_id: int
    plan_name: str | None = None
    status: str | None = None
    renewal_date: str | None = None
    auto_renew: bool | None = None


class RentalHistoryQuery(BaseModel):
    customer_id: int = Field(..., ge=1)


class RentalRow(BaseModel):
    rental_date: str
    title: str


class RentalHistoryResult(BaseModel):
    rentals: list[RentalRow]


class KbQuery(BaseModel):
    query: str = Field(..., min_length=1, max_length=400)


class KbHit(BaseModel):
    title: str
    excerpt: str
    source: str


class KbResult(BaseModel):
    hits: list[KbHit]


class HandoffInput(BaseModel):
    summary: str = Field(..., min_length=1, max_length=2000)
    reason: str = Field(..., min_length=1, max_length=2000)


class HandoffResult(BaseModel):
    ticket_id: str
    status: str


ALL_TOOL_SPECS: list[ToolMcpSpec] = [
    _spec(
        name="search_film_catalog",
        description="Search Pagila films by title with category, rating, rental rate, streaming flag.",
        input_model=FilmCatalogQuery,
        output_model=FilmCatalogResult,
        error_behavior="Returns empty films on no match; DB errors surface as 500 with logged details.",
        ownership_boundary="Read-only film catalog; no customer PII.",
    ),
    _spec(
        name="get_customer_streaming_subscription",
        description="Read fictional streaming_subscription row for a single customer_id.",
        input_model=SubscriptionQuery,
        output_model=SubscriptionLookupResult,
        error_behavior="Raises if DB unavailable; returns null renewal via model if end_date missing.",
        ownership_boundary="Customer-scoped reads only; caller must enforce customer_id match.",
    ),
    _spec(
        name="get_customer_rental_history",
        description="Recent rentals for a customer from Pagila rental/inventory/film joins.",
        input_model=RentalHistoryQuery,
        output_model=RentalHistoryResult,
        error_behavior="Returns empty rentals if none; DB errors logged and propagated.",
        ownership_boundary="Customer-scoped reads only; caller must enforce customer_id match.",
    ),
    _spec(
        name="search_kb",
        description="Local keyword KB over bundled support articles (no network).",
        input_model=KbQuery,
        output_model=KbResult,
        error_behavior="Always returns structured hits (possibly empty).",
        ownership_boundary="Static local KB; no DB access.",
    ),
    _spec(
        name="create_handoff_ticket",
        description="Simulated human escalation ticket (no external ticketing API).",
        input_model=HandoffInput,
        output_model=HandoffResult,
        error_behavior="Always succeeds with synthetic ticket_id.",
        ownership_boundary="Mock escalation only; no account mutations.",
    ),
]
