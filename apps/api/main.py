"""Thin FastAPI entrypoint — deploy as the HTTP service.

After an editable install from the repository root::

    uvicorn streaming_support.api.entrypoint:app --reload --host 0.0.0.0 --port 8000

Or with ``PYTHONPATH=.`` if your layout includes ``apps/``::

    uvicorn apps.api.main:app --reload
"""

from streaming_support.api.entrypoint import app

__all__ = ["app"]
