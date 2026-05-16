"""Minimal async session stub that returns deterministic rows for evals + pytest."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


class _FakeMaps:
    def __init__(self, rows: Sequence[Mapping[str, Any]]) -> None:
        self._rows = list(rows)

    def all(self) -> list[Mapping[str, Any]]:
        return self._rows

    def first(self) -> Mapping[str, Any] | None:
        return self._rows[0] if self._rows else None


class _FakeResult:
    def __init__(self, rows: Sequence[Mapping[str, Any]]) -> None:
        self._rows = list(rows)

    def mappings(self) -> _FakeMaps:
        return _FakeMaps(self._rows)


class FakeAsyncSession:
    """Mimics ``AsyncSession.execute`` for the SQL strings emitted by our tools."""

    async def execute(self, statement: Any, params: Mapping[str, Any] | None = None) -> _FakeResult:
        sql = str(statement).lower()
        params = params or {}
        if "from film" in sql and "streaming_available" in sql:
            return _FakeResult(
                [
                    {
                        "film_id": 1,
                        "title": "ALIEN CENTER",
                        "categories": "Sci-Fi",
                        "rating": "R",
                        "rental_rate": 2.99,
                        "streaming_available": True,
                    }
                ]
            )
        if "from streaming_subscription" in sql:
            return _FakeResult(
                [
                    {
                        "customer_id": int(params.get("cid", 1)),
                        "plan_name": "Premium Monthly",
                        "status": "active",
                        "end_date": None,
                        "auto_renew": True,
                    }
                ]
            )
        if "join rental" in sql or "from rental" in sql:
            return _FakeResult(
                [{"rental_date": "2025-01-01 00:00:00", "title": "Sample Film"}]
            )
        return _FakeResult([])
