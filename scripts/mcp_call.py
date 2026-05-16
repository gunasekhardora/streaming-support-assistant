#!/usr/bin/env python3
"""Call one MCP tool over stdio (demo-friendly; like curl for a single HTTP request).

Usage:
  python scripts/mcp_call.py search_film_catalog '{"query":"alien"}'
  python scripts/mcp_call.py get_customer_streaming_subscription '{"customer_id":1}'
"""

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


async def _run(tool_name: str, arguments: dict) -> int:
    env = {
        **os.environ,
        "DATABASE_URL": os.environ.get(
            "DATABASE_URL",
            "postgresql+asyncpg://pagila:pagila@127.0.0.1:5432/pagila",
        ),
    }
    params = StdioServerParameters(
        command=_python(),
        args=["-m", "apps.pagila_support_mcp.main"],
        cwd=str(_repo_root()),
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=arguments)
            for block in result.content:
                if hasattr(block, "text") and block.text:
                    print(block.text)
    return 0


def main() -> int:
    if len(sys.argv) < 3:
        print(
            'Usage: mcp_call.py <tool_name> \'<json-args>\'',
            file=sys.stderr,
        )
        print(
            "Tools: search_film_catalog, get_customer_streaming_subscription, "
            "get_customer_rental_history",
            file=sys.stderr,
        )
        return 2
    tool_name = sys.argv[1]
    arguments = json.loads(sys.argv[2])
    return anyio.run(_run, tool_name, arguments)


if __name__ == "__main__":
    raise SystemExit(main())
