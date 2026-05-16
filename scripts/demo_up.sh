#!/usr/bin/env bash
# Bootstrap: Postgres + Pagila + Alembic + API container.
# Usage: ./demo  or  ./scripts/demo_up.sh
# Mock triage: ./demo --mock-llm

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
# shellcheck source=docker_cli.sh
source "$ROOT/scripts/docker_cli.sh"

MOCK_MODE=0
if [[ "${1:-}" == "--mock-llm" ]]; then
  MOCK_MODE=1
fi

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "Created .env from .env.example — set OPENAI_API_KEY for live triage."
fi

if [[ "$MOCK_MODE" -eq 1 ]]; then
  export MOCK_LLM=1
else
  export MOCK_LLM=0
  if [[ -z "${OPENAI_API_KEY:-}" ]]; then
    OPENAI_API_KEY="$(grep -E '^[[:space:]]*OPENAI_API_KEY[[:space:]]*=' .env | head -1 | cut -d= -f2- | tr -d ' "'\''')"
    export OPENAI_API_KEY
  fi
  if [[ -z "${OPENAI_API_KEY:-}" ]]; then
    echo "ERROR: OPENAI_API_KEY is required when MOCK_LLM=0. Set it in .env or use --mock-llm." >&2
    exit 1
  fi
fi

docker_cli_init

echo "==> Starting Postgres..."
docker_compose up -d postgres

echo "==> Waiting for Postgres..."
ready=0
for _ in $(seq 1 60); do
  if docker_compose exec -T postgres pg_isready -U pagila -d pagila >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 2
done
if [[ "$ready" -ne 1 ]]; then
  echo "ERROR: Postgres did not become ready in time." >&2
  exit 1
fi

film_count() {
  docker_compose exec -T postgres psql -U pagila -d pagila -tAc "SELECT COUNT(*) FROM film;" 2>/dev/null | tr -d '[:space:]' || true
}

count="$(film_count)"
if [[ -z "$count" ]] || [[ "$count" == "0" ]]; then
  echo "==> Loading Pagila SQL..."
  docker_compose exec -T postgres psql -U pagila -d pagila -q < docker/postgres/00-create-postgres-role.sql
  docker_compose exec -T postgres psql -U pagila -d pagila -q < scripts/pagila_sql/pagila-schema.sql
  docker_compose exec -T postgres psql -U pagila -d pagila -q < scripts/pagila_sql/pagila-data.sql
  count="$(film_count)"
  echo "    film rows: ${count:-0}"
fi

echo "==> Building and starting API (MOCK_LLM=${MOCK_LLM})..."
docker_compose up --build -d api

echo "==> Waiting for API health..."
api_ok=0
for _ in $(seq 1 60); do
  if curl -sf http://127.0.0.1:8000/health | jq -e '.database == "up"' >/dev/null 2>&1; then
    api_ok=1
    break
  fi
  sleep 2
done
if [[ "$api_ok" -ne 1 ]]; then
  echo "Health check failed. API logs:"
  docker_compose logs --tail 40 api
  exit 1
fi

echo "==> Seeding demo customer (customer_id=1 for MCP/API demos)..."
docker_compose exec -T postgres psql -U pagila -d pagila -v ON_ERROR_STOP=1 \
  < "$ROOT/scripts/seed_demo_data.sql"

echo ""
echo "Stack ready at http://127.0.0.1:8000 (docs: /docs)"
echo "  curl -s http://127.0.0.1:8000/health | jq ."
echo "Optional: python scripts/demo_smoke_http.py"
echo "          python scripts/demo_mcp_smoke.py  # requires pip install -e '.[mcp]'"
echo "          ./mcp-inspector  # MCP Inspector UI (customer_id=1 in get_* tools)"
