"""Health and readiness."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import text

from streaming_support.db.session import get_session_factory

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict[str, str]:
    db_state = "down"
    alembic_rev = "unknown"
    try:
        factory = get_session_factory()
        async with factory() as session:
            await session.execute(text("SELECT 1"))
            db_state = "up"
            row = (await session.execute(text("SELECT version_num FROM alembic_version"))).first()
            if row is not None:
                alembic_rev = str(row[0])
    except Exception:
        # Any database error marks the DB as down; /health still returns JSON.
        db_state = "down"

    status = "ok" if db_state == "up" else "degraded"
    return {"status": status, "database": db_state, "alembic": alembic_rev}
