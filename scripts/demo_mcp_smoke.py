#!/usr/bin/env python3
"""MCP stdio smoke: list tools and call all three DB tools against real Postgres."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _python() -> str:
    root = _repo_root()
    for candidate in (
        root / ".venv" / "bin" / "python",
        root / ".venv" / "Scripts" / "python.exe",
    ):
        if candidate.is_file():
            return str(candidate)
    return sys.executable


def _database_url() -> str:
    return os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://pagila:pagila@127.0.0.1:5432/pagila",
    )


async def _run() -> int:
    env = {**os.environ, "DATABASE_URL": _database_url()}
    params = StdioServerParameters(
        command=_python(),
        args=["-m", "apps.pagila_support_mcp.main"],
        cwd=str(_repo_root()),
        env=env,
    )
    failures = 0

    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            names = {t.name for t in listed.tools}
            expected = {
                "search_film_catalog",
                "get_customer_rental_history",
                "get_customer_streaming_subscription",
            }
            missing = expected - names
            if missing:
                print(f"FAIL list_tools: missing {missing}")
                return 1
            print(f"OK   list_tools: {sorted(names)}")

            calls = [
                ("search_film_catalog", {"query": "alien"}),
                ("get_customer_streaming_subscription", {"customer_id": 1}),
                ("get_customer_rental_history", {"customer_id": 1}),
            ]
            for tool_name, arguments in calls:
                result = await session.call_tool(tool_name, arguments=arguments)
                text_blocks = [
                    c.text for c in result.content if hasattr(c, "text") and c.text
                ]
                if not text_blocks:
                    print(f"FAIL {tool_name}: empty content")
                    failures += 1
                    continue
                try:
                    payload = json.loads(text_blocks[0])
                except json.JSONDecodeError:
                    print(f"FAIL {tool_name}: not JSON")
                    failures += 1
                    continue
                print(f"OK   {tool_name}: keys={list(payload.keys())}")

    return failures


def main() -> int:
    try:
        return anyio.run(_run)
    except ImportError:
        print(
            "Install MCP extra: pip install -e \".[mcp]\"",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
