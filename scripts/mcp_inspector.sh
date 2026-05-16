#!/usr/bin/env bash
# Launch MCP Inspector against pagila-support-mcp (stdio).
# Requires: ./demo (or stack up), host .venv with pip install -e ".[mcp]", Node.js/npm for npx.
# Usage: ./scripts/mcp_inspector.sh   or   ./mcp-inspector

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
# shellcheck source=docker_cli.sh
source "$ROOT/scripts/docker_cli.sh"

if [[ ! -f .env ]]; then
  echo "Missing .env — run ./demo first (copies .env.example)." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1091
source .env
set +a

export DATABASE_URL="${DATABASE_URL:-postgresql+asyncpg://pagila:pagila@127.0.0.1:5432/pagila}"

PY=""
for candidate in .venv/bin/python .venv/Scripts/python.exe; do
  if [[ -x "$candidate" ]]; then
    PY="$candidate"
    break
  fi
done
if [[ -z "$PY" ]]; then
  echo "No .venv python — run: python3 -m venv .venv && .venv/bin/pip install -e \".[mcp]\"" >&2
  exit 1
fi

docker_cli_init

if ! curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
  echo "API not healthy — run ./demo first." >&2
  exit 1
fi

echo "==> Refreshing demo seed (customer_id=1)..."
docker_compose exec -T postgres psql -U pagila -d pagila -v ON_ERROR_STOP=1 \
  < "$ROOT/scripts/seed_demo_data.sql"

echo "==> MCP Inspector (stdio server: pagila-support-mcp)"
echo "    Demo tools: get_customer_rental_history / get_customer_streaming_subscription"
echo "    Arguments:  {\"customer_id\": 1}   (not 0 — Pagila has no customer 0)"
echo ""

exec npx --yes @modelcontextprotocol/inspector "$PY" -m apps.pagila_support_mcp.main
