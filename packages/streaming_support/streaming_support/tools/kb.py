"""Local keyword knowledge base (bundled JSON)."""

from __future__ import annotations

import json
from importlib import resources
from typing import Any

from streaming_support.tools.mcp_metadata import KbHit, KbResult
from streaming_support.tools.tool_logging import with_tool_logging


def _load_articles() -> list[dict[str, Any]]:
    raw = resources.files("streaming_support.kb").joinpath("articles.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    return list(data["articles"])


@with_tool_logging("search_kb")
async def search_kb(*, query: str, conversation_id: str) -> KbResult:
    """Keyword overlap on bundled articles only—not semantic search or full RAG."""
    q = query.lower().strip()
    tokens = [t for t in q.replace(",", " ").split() if len(t) > 2]
    hits: list[KbHit] = []
    for art in _load_articles():
        hay = f"{art['title']} {art['body']}".lower()
        if any(t in hay for t in tokens) or any(t in hay for t in q.split()):
            hits.append(
                KbHit(
                    title=str(art["title"]),
                    excerpt=str(art["excerpt"]),
                    source=str(art["source"]),
                )
            )
    # Dedupe by source
    seen: set[str] = set()
    unique: list[KbHit] = []
    for h in hits:
        if h.source in seen:
            continue
        seen.add(h.source)
        unique.append(h)
    return KbResult(hits=unique[:5])
