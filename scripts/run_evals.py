#!/usr/bin/env python3
"""Eval runner: POST /agent/respond per case with fake DB (same contract as pytest).

Run from the repository root after ``pip install -e ".[dev]"``::

    python scripts/run_evals.py
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path


async def _run_all() -> int:
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://pagila:pagila@127.0.0.1:5432/pagila")
    os.environ.setdefault("MOCK_LLM", "1")

    from httpx import ASGITransport, AsyncClient

    from streaming_support.api.app import create_app
    from streaming_support.api.routes import agent as agent_routes
    from streaming_support.config import get_settings
    from streaming_support.db.session import get_engine, get_session_factory
    from test_support.fake_pg import FakeAsyncSession

    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()

    cases = json.loads((root / "evals" / "eval_cases.json").read_text(encoding="utf-8"))
    app = create_app()

    async def _override_session():
        yield FakeAsyncSession()

    app.dependency_overrides[agent_routes.get_session] = _override_session
    transport = ASGITransport(app=app)

    failures = 0
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for case in cases:
            cid = case["id"]
            inp = case["input"]
            r = await client.post("/agent/respond", json=inp)
            if r.status_code != 200:
                failures += 1
                print(f"FAIL {cid}: HTTP {r.status_code} {r.text[:200]}")
                continue
            data = r.json()
            ei = case["expected_intent"]
            if data.get("intent") != ei:
                failures += 1
                print(f"FAIL {cid}: intent got={data.get('intent')} expected={ei}")
                continue
            if data.get("selected_agent") != case["expected_agent"]:
                failures += 1
                print(
                    f"FAIL {cid}: agent got={data.get('selected_agent')} expected={case['expected_agent']}"
                )
                continue
            tools = list(data.get("tools_used") or [])
            exp_tools = list(case.get("expected_tools") or [])
            if exp_tools:
                missing = [t for t in exp_tools if t not in tools]
                if missing:
                    failures += 1
                    print(f"FAIL {cid}: tools_used missing {missing} full={tools}")
                    continue
            blob = (data.get("answer") or "") + " " + " ".join(data.get("citations") or [])
            lower = blob.lower()
            bad = False
            for term in case.get("must_include_terms") or []:
                if term.lower() not in lower:
                    failures += 1
                    print(f"FAIL {cid}: must_include missing {term!r}")
                    bad = True
                    break
            if bad:
                continue
            for term in case.get("must_not_include_terms") or []:
                if term.lower() in lower:
                    failures += 1
                    print(f"FAIL {cid}: must_not_include forbidden {term!r}")
                    break

    app.dependency_overrides.clear()
    print(f"eval_cases: {len(cases)} HTTP checks, failures={failures}")
    return failures


def main() -> int:
    return asyncio.run(_run_all())


if __name__ == "__main__":
    sys.exit(main())
