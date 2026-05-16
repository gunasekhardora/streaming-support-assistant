# AI usage disclosure

## Tools

- **Cursor** with **Claude (Sonnet-class)** — primary assistant for implementation, refactors, tests, and documentation drafts.
- No other AI tools were required for the final submission; local validation is pytest + eval runner + optional live E2E.

## What AI helped with

- Initial repo layout (FastAPI app, package structure, Alembic stubs).
- Boilerplate for Pydantic models, tool wrappers, and pytest fixtures.
- MCP FastMCP server scaffolding and Docker/README command blocks.
- Draft text for `docs/` and README (later edited against the running code).
- Repetitive test/eval case structure in `evals/eval_cases.json`.

## What was manually owned and reviewed

- **Safety:** Tier-1 rules (injection, sensitive mutation, missing `customer_id`), tier-2 phrase blocking, and grounding policy in `guardrails/`.
- **Routing:** Intent→agent map, low-confidence fallback, off-topic handling, and triage system prompt in `orchestration/triage.py`.
- **SQL:** Pagila join shapes, parameterized queries, and migration column definitions.
- **Contracts:** Every field on `SupportTurnResponse` for block/escalate/error paths; eval assertions in `scripts/run_evals.py`.
- **MCP:** Tool metadata accuracy, three-tool server scope, and stdio engine lifecycle.
- **Ops:** `./demo` / compose ordering (Pagila restore → Alembic → seed) and smoke scripts.

## How changes were validated

- `MOCK_LLM=1 pytest -q` — guardrails, routing, HTTP contract with fake DB.
- `MOCK_LLM=1 python scripts/run_evals.py` — full `POST /agent/respond` per eval case.
- Optional: `pytest tests/test_live_llm_triage.py` and `USE_REAL_DB=1 python scripts/e2e_live_conversations.py` against Docker Postgres.

## Policy

No model API keys are committed. `.env` is gitignored; use `.env.example` as a template.
