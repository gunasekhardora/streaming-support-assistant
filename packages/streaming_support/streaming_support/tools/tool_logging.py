"""Decorator + helpers for structured tool-call logging."""

from __future__ import annotations

import functools
import time
from collections.abc import Awaitable, Callable
from typing import ParamSpec, TypeVar

import logging

from streaming_support.logging_utils import log_event

TOOL_LOG = logging.getLogger("streaming_support.tool")

P = ParamSpec("P")
R = TypeVar("R")


def with_tool_logging(tool_name: str) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Awaitable[R]]]:
    def decorator(fn: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
        @functools.wraps(fn)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            conversation_id = kwargs.get("conversation_id", "unknown")
            start = time.perf_counter()
            status = "ok"
            err: str | None = None
            try:
                return await fn(*args, **kwargs)
            except Exception as exc:
                # Log any tool failure here, then re-raise so callers still handle the error.
                status = "error"
                err = repr(exc)
                raise
            finally:
                latency_ms = round((time.perf_counter() - start) * 1000, 2)
                log_event(
                    TOOL_LOG,
                    "tool_call",
                    conversation_id=conversation_id,
                    tool_name=tool_name,
                    status=status,
                    latency_ms=latency_ms,
                    error=err,
                )

        return wrapper

    return decorator
