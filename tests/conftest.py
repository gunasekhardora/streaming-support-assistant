"""Pytest fixtures and default environment for tests."""

from __future__ import annotations

import os

import pytest

from streaming_support.config import get_settings
from streaming_support.db.session import get_engine, get_session_factory


@pytest.fixture(autouse=True)
def _reset_caches() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://pagila:pagila@127.0.0.1:5432/pagila")
    os.environ.setdefault("MOCK_LLM", "1")
    yield
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
