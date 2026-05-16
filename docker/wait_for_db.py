"""Wait until Postgres accepts connections (asyncpg DSN)."""

from __future__ import annotations

import asyncio
import os
import sys

import asyncpg


def _dsn() -> str:
    url = os.environ.get("DATABASE_URL", "")
    if not url:
        raise SystemExit("DATABASE_URL is required")
    return url.replace("postgresql+asyncpg://", "postgresql://")


async def _wait() -> None:
    dsn = _dsn()
    for i in range(60):
        try:
            conn = await asyncpg.connect(dsn=dsn)
            await conn.close()
            return
        except Exception:
            # Postgres may not be listening yet; retry until timeout.
            await asyncio.sleep(1)
    raise SystemExit("Postgres did not become ready in time")


if __name__ == "__main__":
    asyncio.run(_wait())
    sys.stdout.write("db_ready\n")
