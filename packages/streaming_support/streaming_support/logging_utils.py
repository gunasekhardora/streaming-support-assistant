"""Structured logging helpers for routing, tools, and guardrails."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

LOG = logging.getLogger("streaming_support")


def log_event(logger: logging.Logger, event: str, **fields: Any) -> None:
    payload = {"ts": datetime.now(tz=UTC).isoformat(), "event": event, **fields}
    logger.info(json.dumps(payload, default=str))
