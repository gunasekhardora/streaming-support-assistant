FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md alembic.ini requirements-lock.txt ./
COPY alembic ./alembic
COPY packages ./packages
COPY apps ./apps
COPY docker ./docker
COPY scripts ./scripts
COPY evals ./evals
COPY tests ./tests

RUN pip install --no-cache-dir -e ".[dev,mcp]"
RUN chmod +x /app/docker/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["uvicorn", "streaming_support.api.entrypoint:app", "--host", "0.0.0.0", "--port", "8000"]
