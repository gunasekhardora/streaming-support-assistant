# Streaming support assistant (Pagila)

Multi-agent **streaming and rental support** API on the **Pagila** Postgres sample DB: FastAPI, Alembic migrations, guardrails, typed tools, and a stdio **MCP** server for DB reads.

| Doc | Contents |
|-----|----------|
| [`docs/design.md`](docs/design.md) | Architecture, routing, guardrails, MCP, tradeoffs |
| [`docs/implementation_plan.md`](docs/implementation_plan.md) | Checklist, assumptions, testing, limitations |
| [`docs/ai_usage.md`](docs/ai_usage.md) | AI tooling disclosure |

## Run it

From the repo root in **bash** (WSL, Linux, or macOS). On Windows, use WSL or Git Bash so `./demo` and `./mcp-inspector` run as shell scripts.

**Prerequisites:** Docker + Docker Compose, `curl`, `jq`. For MCP Inspector: **Python 3.12+**, **Node.js** (for `npx`), and a one-time host venv (below).

### 1. Bootstrap the stack

```bash
chmod +x demo mcp-inspector   # once, if needed
./demo
```

`./demo` creates `.env` from `.env.example` when missing, starts Postgres, loads Pagila if the volume is empty, runs Alembic migrations, builds and starts the API, seeds demo data for **`customer_id = 1`**, and waits until `http://127.0.0.1:8000/health` reports the database is up.

Set `OPENAI_API_KEY` in `.env` before `./demo`, or use mock triage (no OpenAI):

```bash
./demo --mock-llm
```

**API:** http://127.0.0.1:8000 — **Swagger UI:** http://127.0.0.1:8000/docs (ReDoc: http://127.0.0.1:8000/redoc).

Quick check:

```bash
curl -s http://127.0.0.1:8000/health | jq .
```

Example agent turn (`MOCK_LLM=0` uses OpenAI for routing only; answers come from tools/KB):

```bash
curl -s -X POST http://127.0.0.1:8000/agent/respond \
  -H 'Content-Type: application/json' \
  -d '{"customer_id":1,"conversation_id":"demo-1","message":"Is Alien available for streaming?"}' \
  | jq .
```

### 2. MCP Inspector (optional UI for DB tools)

One-time host setup (Inspector runs the MCP server on your machine, not inside the API container):

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[mcp]"
```

With the stack still up from `./demo`, in a **second terminal**:

```bash
./mcp-inspector
```

Opens the [MCP Inspector](https://github.com/modelcontextprotocol/inspector) UI against `pagila-support-mcp` (stdio). The script refreshes demo seed data and prints hints for tool arguments.

| Tool | Example arguments |
|------|-------------------|
| `search_film_catalog` | `{"query": "alien"}` |
| `get_customer_rental_history` | `{"customer_id": 1}` |
| `get_customer_streaming_subscription` | `{"customer_id": 1}` |

Use **`customer_id`: 1** for customer tools (Pagila has no customer `0`).

**Cursor IDE:** project MCP is configured in `.cursor/mcp.json` (stdio via WSL on Windows). Enable `pagila-support-mcp` in Cursor settings after `./demo`; same tools and DB as Inspector.

In an **Agent** chat with MCP enabled, paste prompts like these (they ask the model to call `pagila-support-mcp`, not guess from memory):

- *Use pagila-support-mcp `search_film_catalog` with query `alien` and show me the JSON.*
- *Use pagila-support-mcp to answer: What movies have I rented recently? My customer_id is 1.*
- *Use pagila-support-mcp `get_customer_streaming_subscription` for customer_id 1 and summarize my plan.*

KB and handoff tools are API-only; all tool contracts live in `packages/streaming_support/streaming_support/tools/mcp_metadata.py`.

## Configuration

| Variable | Default | Notes |
|----------|---------|--------|
| `DATABASE_URL` | `postgresql+asyncpg://pagila:pagila@localhost:5432/pagila` | Host URL; Compose uses `postgres:5432` inside the API container |
| `MOCK_LLM` | `0` | `0` = OpenAI JSON triage; `1` = keyword/mock triage |
| `OPENAI_API_KEY` | — | Required when `MOCK_LLM=0` |
| `OPENAI_MODEL` | see `.env.example` | Small model for triage only |

Copy `.env.example` to `.env` manually only if you prefer; `./demo` copies it when `.env` is absent. Do not commit secrets.

## Database

- **Baseline:** [Pagila](https://github.com/devrimgunduz/pagila) (`scripts/pagila_sql/`).
- **Migrations:** `film.streaming_available`; `streaming_subscription` (demo seed for customer `1` via `./demo` / `./mcp-inspector`).

## Development (optional)

| Command | Purpose |
|---------|---------|
| `python scripts/demo_smoke_http.py` | HTTP smoke over `evals/eval_cases.json` (stack must be up) |
| `python scripts/demo_mcp_smoke.py` | MCP stdio smoke (needs `.[mcp]` venv) |
| `.venv/bin/python scripts/mcp_call.py <tool> '<json>'` | Single MCP tool call from CLI |
| `MOCK_LLM=1 .venv/bin/pytest -q` | Unit/integration tests (fake DB in `test_support/`) |
| `MOCK_LLM=1 .venv/bin/python scripts/run_evals.py` | Offline eval runner |
| `MOCK_LLM=0 USE_REAL_DB=1 .venv/bin/python scripts/e2e_live_conversations.py` | Live LLM + real DB |

Install dev deps: `pip install -e ".[dev]"` in `.venv`.

## Repository layout

| Path | Role |
|------|------|
| `packages/streaming_support/streaming_support/` | Core: API, orchestration, agents, tools, guardrails |
| `apps/api/` | HTTP entry |
| `apps/pagila_support_mcp/` | MCP stdio entry |
| `demo`, `mcp-inspector` | Stack bootstrap; MCP Inspector launcher |
| `scripts/demo_up.sh`, `scripts/mcp_inspector.sh` | Implementations for the wrappers above |
| `alembic/`, `scripts/pagila_sql/` | Migrations and Pagila SQL |
| `tests/`, `evals/` | Tests and eval cases |
| `docs/` | Design, implementation plan, AI usage (see table above) |

## Limits

No production UI, payments, customer authentication, multi-turn memory, or full deployment automation. See `docs/design.md` for non-goals.
