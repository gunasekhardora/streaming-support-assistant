# Implementation plan

Architecture and routing detail: [design.md](design.md).  
Run commands and env vars: [README](../README.md).  
AI tooling disclosure: [ai_usage.md](ai_usage.md).

## Scope and timebox

Core delivery targets a **4–6 hour** take-home scope: clean architecture, tests, evals, and honest tradeoffs over extra features. In scope: custom orchestration, five typed tools, seven agent roles, guardrails, Alembic, Docker one-liner (`./demo`), MCP metadata + working `pagila-support-mcp`, 12 HTTP evals. Deferred or bonus-only: SSE streaming, Langfuse, full MCP surface for KB/handoff, production auth.

## As-built checklist

| Requirement | Evidence |
|-------------|----------|
| `POST /agent/respond` structured JSON (all paths) | `api/schemas.py`, `tests/test_agent_respond.py` |
| Pagila + 2 migrations + seed | `scripts/pagila_sql/`, `alembic/versions/`, `./demo` |
| Seven agent behaviors | `agents/*`, `orchestration/triage.py`, `orchestration/service.py` |
| Five typed tools + tool logging | `tools/*`, `tools/tool_logging.py` |
| MCP metadata (5 tools) | `tools/mcp_metadata.py` |
| MCP server (3 DB tools) | `mcp_app.py`, `apps/pagila_support_mcp/` |
| ≥10 eval cases + official prompts | `evals/eval_cases.json` (12), `scripts/run_evals.py` |
| Guardrail + safety cases | `tests/test_guardrails.py`, evals ev_006–ev_008 |
| Observability | Structured logs; optional OTLP via `.[otel]` |

## Phases completed

1. **Contracts** — Request/response models; full JSON on block/escalate/error paths.
2. **Database** — Alembic: `film.streaming_available`, `streaming_subscription`, demo seed.
3. **Tools** — Five tools + `tool_call` logging (latency, errors).
4. **MCP** — Metadata for all tools; `pagila-support-mcp` (catalog, rentals, subscription).
5. **Orchestration** — Tier-1 → triage → specialists → grounding → tier-2 (`orchestration/service.py`).
6. **Grounding** — Off-topic / `out_of_scope`; post-tool `enforce_answer_grounding`.
7. **Tests + evals** — pytest (`tests/`, fake DB in `test_support/fake_pg.py`); 12 evals with HTTP assertions.
8. **Ops** — `docker-compose.yml`, `./demo`, `mcp-inspector`; smoke scripts (`demo_smoke_http.py`, `demo_mcp_smoke.py`, `mcp_call.py`).
9. **Live validation** — `e2e_live_conversations.py` (10 conversations, real DB + LLM triage).
10. **Contributor UX** — `.cursor/skills/` (quality gate, DB tool + MCP, Pagila migrate); `.cursor/mcp.json`.
11. **Optional OTLP** — `.[otel]` + `OTEL_EXPORTER_OTLP_ENDPOINT`.

## Assumptions

- [Pagila](https://github.com/devrimgunduz/pagila) is restored into Postgres **before** `alembic upgrade head` (see README / `./demo`).
- `customer_id` is Pagila `customer.customer_id`; demo data uses **`customer_id = 1`**.
- `MOCK_LLM=1` for CI and offline evals without an OpenAI key.
- Bash/WSL for `./demo` and `./mcp-inspector` on Windows hosts.

## Testing approach

| Layer | Command | Env / deps |
|-------|---------|------------|
| Unit + integration | `MOCK_LLM=1 pytest -q` | Fake DB via `test_support/fake_pg.py` |
| Eval runner (HTTP) | `MOCK_LLM=1 python scripts/run_evals.py` | Asserts intent, agent, tools, must-include/must-not |
| Live LLM triage | `pytest tests/test_live_llm_triage.py` | `MOCK_LLM` unset, `OPENAI_API_KEY` set |
| Structured LLM helpers | `pytest tests/test_llm_structured.py` | Mocked OpenAI client |
| Off-topic routing | `pytest tests/test_off_topic.py` | Fake DB |
| Stack smoke (HTTP) | `python scripts/demo_smoke_http.py` | `./demo` up |
| Stack smoke (MCP) | `python scripts/demo_mcp_smoke.py` | `.[mcp]` venv |
| E2E conversations | `MOCK_LLM=0 USE_REAL_DB=1 python scripts/e2e_live_conversations.py` | Docker + Pagila + key |
| Manual | Swagger `/docs` → `POST /agent/respond` | `./demo` |

Install dev extras: `pip install -e ".[dev]"` (and `.[mcp]` for MCP scripts).

## Known limitations

- **No conversation history** across requests sharing a `conversation_id`.
- **Mock triage** uses keywords; **live LLM triage** can mis-route (e.g. payment how-to vs subscription) while answers stay tool-grounded.
- **CatalogAgent** uses simple title-query stripping (`extract_title_query`); genre/category questions rely on SQL `ILIKE` over the passed query string.
- **Tier-2** is phrase-based, not an LLM reviewer.
- **MCP server** omits KB/handoff; metadata for all five tools remains in-process.
- **Dispatch** unknown agent name falls back to `KnowledgeAgent`.
- No SSE streaming; Langfuse not wired (OTLP opt-in only).

## Out of scope (explicit)

Production UI, real payments, customer authentication, perfect RAG, deploying all five tools via MCP, multi-turn memory. See [design.md](design.md) non-goals.
